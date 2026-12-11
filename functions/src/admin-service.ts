import { randomBytes, createHash } from 'node:crypto';
import { FieldPath, FieldValue, Timestamp, type Transaction } from 'firebase-admin/firestore';
import { HttpsError, type CallableRequest } from 'firebase-functions/v2/https';
import { auth, db } from './firebase';

const DAY_MS = 24 * 60 * 60 * 1000;
const INVITATION_TTL_MS = 7 * DAY_MS;
const TRIAL_MS = 30 * DAY_MS;
const TRIAL_LIMIT = 5;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const SUBSCRIPTION_STATUSES = new Set(['trialing', 'active', 'past_due', 'canceled', 'expired']);
const PLAN_LIMITS: Record<string, number> = { trial: TRIAL_LIMIT, starter: 10, plus: 25 };

type TokenClaims = Record<string, unknown> & { email?: string; email_verified?: boolean };
type AdminRequest<T = Record<string, unknown>> = {
  auth?: { uid: string; token: TokenClaims } | null;
  data: T;
};
type VerifiedIdentity = { uid: string; email: string; emailNormalized: string };
type MutationResult<T> = { result: T; postCommit?: 'revokeTokens'; subjectUid?: string };
type MutationFn<T> = (tx: Transaction, actor: VerifiedIdentity) => Promise<MutationResult<T>>;

const adminRef = (uid: string) => db.doc(`platformAdmins/${uid}`);
const accountRef = (uid: string) => db.doc(`coachAccounts/${uid}`);
const subscriptionRef = (uid: string) => db.doc(`subscriptions/${uid}`);
const tenantRef = (uid: string) => db.doc(`coachTenants/${uid}`);

function fail(code: ConstructorParameters<typeof HttpsError>[0], message: string): never {
  throw new HttpsError(code, message);
}

function normalizeEmail(value: unknown): string {
  if (typeof value !== 'string' || value.length > 254) return fail('invalid-argument', 'Correo inválido.');
  const normalized = value.trim().toLowerCase();
  if (!EMAIL_RE.test(normalized)) return fail('invalid-argument', 'Correo inválido.');
  return normalized;
}

function requiredString(value: unknown, field: string, max = 128): string {
  if (typeof value !== 'string') return fail('invalid-argument', `${field} inválido.`);
  const normalized = value.trim();
  if (!normalized || normalized.length > max) return fail('invalid-argument', `${field} inválido.`);
  return normalized;
}

function requestId(value: unknown): string {
  const id = requiredString(value, 'requestId', 128);
  if (!/^[A-Za-z0-9_-]{8,128}$/.test(id)) return fail('invalid-argument', 'requestId inválido.');
  return id;
}

function hash(value: string): string { return createHash('sha256').update(value).digest('hex'); }
function payloadHash(payload: unknown): string { return hash(JSON.stringify(payload)); }
function safeTimestamp(value: unknown): string | null {
  return value instanceof Timestamp ? value.toDate().toISOString() : null;
}

function authenticatedUid(request: AdminRequest): string {
  if (!request.auth?.uid) return fail('unauthenticated', 'Se requiere una sesión autenticada.');
  return request.auth.uid;
}

async function verifiedIdentity(uid: string, token?: TokenClaims): Promise<VerifiedIdentity> {
  let user;
  try { user = await auth.getUser(uid); }
  catch { return fail('unauthenticated', 'No se pudo verificar la identidad.'); }
  const emailNormalized = (user.email || '').trim().toLowerCase();
  const tokenEmail = (token?.email || '').trim().toLowerCase();
  const tokenMismatch = token !== undefined && (token.email_verified !== true || tokenEmail !== emailNormalized);
  if (user.disabled || !user.emailVerified || !emailNormalized || !EMAIL_RE.test(emailNormalized)
      || tokenMismatch) {
    return fail('permission-denied', 'La cuenta requiere un correo verificado y vigente.');
  }
  return { uid, email: user.email!, emailNormalized };
}

async function requireAdmin(request: AdminRequest): Promise<VerifiedIdentity> {
  const uid = authenticatedUid(request);
  const identity = await verifiedIdentity(uid, request.auth?.token);
  const snapshot = await adminRef(uid).get();
  if (!snapshot.exists || snapshot.data()?.active !== true
      || snapshot.data()?.emailNormalized !== identity.emailNormalized) {
    return fail('permission-denied', 'La cuenta no tiene autorización administrativa vigente.');
  }
  return identity;
}

function assertAdminSnapshot(snapshot: FirebaseFirestore.DocumentSnapshot, identity: VerifiedIdentity): void {
  if (!snapshot.exists || snapshot.data()?.active !== true
      || snapshot.data()?.emailNormalized !== identity.emailNormalized) {
    fail('permission-denied', 'La autorización administrativa fue revocada.');
  }
}

function operationRef(uid: string, id: string) { return db.doc(`adminOperations/${hash(`${uid}:${id}`)}`); }

async function adminMutation<T>(
  request: AdminRequest,
  action: string,
  subjectUid: string,
  key: string,
  payload: unknown,
  mutate: MutationFn<T>
): Promise<T & { replayed?: boolean }> {
  const actor = await requireAdmin(request);
  const keyHash = hash(`${actor.uid}:${key}`);
  const opRef = operationRef(actor.uid, key);
  const auditRef = db.doc(`adminAudit/${keyHash}`);
  const fingerprint = payloadHash({ action, subjectUid, payload });
  const committed = await db.runTransaction(async tx => {
    const [adminSnapshot, operationSnapshot] = await Promise.all([tx.get(adminRef(actor.uid)), tx.get(opRef)]);
    assertAdminSnapshot(adminSnapshot, actor);
    if (operationSnapshot.exists) {
      const old = operationSnapshot.data()!;
      if (old.action !== action || old.payloadHash !== fingerprint) {
        fail('already-exists', 'requestId ya fue utilizado para otra operación.');
      }
      return { result: old.result as T, replayed: true, postCommit: old.postCommit as MutationResult<T>['postCommit'], subjectUid: old.subjectUid as string | undefined };
    }
    const outcome = await mutate(tx, actor);
    tx.create(opRef, {
      action, subjectUid, payloadHash: fingerprint, actorUid: actor.uid,
      result: outcome.result, postCommit: outcome.postCommit || null,
      createdAt: FieldValue.serverTimestamp()
    });
    tx.create(auditRef, {
      actorUid: actor.uid, action, subjectUid, requestIdHash: hash(key),
      result: 'success', occurredAt: FieldValue.serverTimestamp()
    });
    return { ...outcome, replayed: false };
  });
  if (committed.postCommit === 'revokeTokens' && committed.subjectUid) {
    await auth.revokeRefreshTokens(committed.subjectUid);
  }
  return { ...(committed.result as object), replayed: committed.replayed } as T & { replayed?: boolean };
}

async function recordAdminRead(actor: VerifiedIdentity, action: string, key: string, payload: unknown): Promise<void> {
  const opRef = operationRef(actor.uid, key);
  const auditRef = db.doc(`adminAudit/${hash(`${actor.uid}:${key}`)}`);
  const fingerprint = payloadHash({ action, payload });
  await db.runTransaction(async tx => {
    const [adminSnapshot, operationSnapshot] = await Promise.all([tx.get(adminRef(actor.uid)), tx.get(opRef)]);
    assertAdminSnapshot(adminSnapshot, actor);
    if (operationSnapshot.exists) {
      if (operationSnapshot.data()?.action !== action || operationSnapshot.data()?.payloadHash !== fingerprint) {
        fail('already-exists', 'requestId ya fue utilizado para otra operación.');
      }
      return;
    }
    tx.create(opRef, { action, payloadHash: fingerprint, actorUid: actor.uid, createdAt: FieldValue.serverTimestamp() });
    tx.create(auditRef, {
      actorUid: actor.uid, action, requestIdHash: hash(key), result: 'success',
      occurredAt: FieldValue.serverTimestamp()
    });
  });
}

export async function inviteCoach(request: AdminRequest<{ email: unknown; requestId: unknown }>) {
  const emailNormalized = normalizeEmail(request.data.email);
  const key = requestId(request.data.requestId);
  const token = randomBytes(32).toString('base64url');
  const invitationId = hash(token);
  const expiresAt = Timestamp.fromMillis(Date.now() + INVITATION_TTL_MS);
  const result = await adminMutation(request, 'coach.invited', emailNormalized, key, { emailNormalized }, async (tx, actor) => {
    const invitationRef = db.doc(`invitations/${invitationId}`);
    const existingAccountQuery = db.collection('coachAccounts').where('emailNormalized', '==', emailNormalized).limit(1);
    const [accountMatches, invitationSnapshot] = await Promise.all([tx.get(existingAccountQuery), tx.get(invitationRef)]);
    if (!accountMatches.empty) fail('already-exists', 'Ya existe una cuenta de coach para este correo.');
    if (invitationSnapshot.exists) fail('already-exists', 'La invitación ya existe.');
    tx.create(invitationRef, {
      emailNormalized, coachUid: null, status: 'pending', expiresAt,
      createdBy: actor.uid, createdAt: FieldValue.serverTimestamp()
    });
    return { result: { invitationId, expiresAt: expiresAt.toDate().toISOString() } };
  });
  // A replay deliberately returns no bearer token: only the first response reveals it.
  return { ...result, invitationToken: result.replayed ? null : token };
}

export async function acceptCoachInvitation(request: AdminRequest<{ invitationToken: unknown }>) {
  const uid = authenticatedUid(request);
  const identity = await verifiedIdentity(uid, request.auth?.token);
  const token = requiredString(request.data.invitationToken, 'invitationToken', 128);
  if (!/^[A-Za-z0-9_-]{40,64}$/.test(token)) fail('permission-denied', 'La invitación no es válida.');
  const invitationId = hash(token);
  const invitationRef = db.doc(`invitations/${invitationId}`);
  const coachRef = accountRef(uid);
  const targetTenantRef = tenantRef(uid);
  const auditRef = db.collection('adminAudit').doc();
  return db.runTransaction(async tx => {
    const [invitationSnapshot, coachSnapshot, tenantSnapshot] = await Promise.all([
      tx.get(invitationRef), tx.get(coachRef), tx.get(targetTenantRef)
    ]);
    if (!invitationSnapshot.exists) fail('permission-denied', 'La invitación no es válida.');
    const invitation = invitationSnapshot.data()!;
    if (invitation.status === 'accepted' && invitation.acceptedByUid === uid && coachSnapshot.exists) {
      return { coachUid: uid, accountStatus: coachSnapshot.data()?.accountStatus, replayed: true };
    }
    if (invitation.status !== 'pending') fail('permission-denied', 'La invitación ya no está disponible.');
    if (!(invitation.expiresAt instanceof Timestamp) || invitation.expiresAt.toMillis() <= Date.now()) {
      fail('deadline-exceeded', 'La invitación venció.');
    }
    if (invitation.emailNormalized !== identity.emailNormalized) {
      fail('permission-denied', 'El correo verificado no coincide con la invitación.');
    }
    if (coachSnapshot.exists || tenantSnapshot.exists) fail('already-exists', 'La cuenta de coach ya existe.');
    tx.update(invitationRef, {
      status: 'accepted', coachUid: uid, acceptedByUid: uid,
      acceptedAt: FieldValue.serverTimestamp()
    });
    tx.create(coachRef, {
      accountStatus: 'pending', email: identity.email, emailNormalized: identity.emailNormalized,
      invitationId, invitationAcceptedAt: FieldValue.serverTimestamp(), createdAt: FieldValue.serverTimestamp()
    });
    tx.create(targetTenantRef, { ownerUid: uid, createdAt: FieldValue.serverTimestamp() });
    tx.create(auditRef, {
      actorUid: uid, action: 'coach.invitation.accepted', subjectUid: uid,
      invitationId, occurredAt: FieldValue.serverTimestamp()
    });
    return { coachUid: uid, accountStatus: 'pending', replayed: false };
  });
}

export async function activateCoach(request: AdminRequest<{ coachUid: unknown; requestId: unknown }>) {
  const coachUid = requiredString(request.data.coachUid, 'coachUid');
  const key = requestId(request.data.requestId);
  const coachAuth = await verifiedIdentity(coachUid);
  return adminMutation(request, 'coach.activated', coachUid, key, { coachUid }, async tx => {
    const coachSnapshot = await tx.get(accountRef(coachUid));
    const subSnapshot = await tx.get(subscriptionRef(coachUid));
    const tenantSnapshot = await tx.get(tenantRef(coachUid));
    const activeMemberships = await tx.get(db.collection(`coachTenants/${coachUid}/memberships`).where('status', '==', 'active'));
    if (!coachSnapshot.exists) fail('not-found', 'No se encontró la cuenta de coach.');
    if (!tenantSnapshot.exists) fail('failed-precondition', 'El tenant del coach no está inicializado.');
    const coach = coachSnapshot.data()!;
    if (coach.emailNormalized !== coachAuth.emailNormalized) fail('failed-precondition', 'La identidad del coach cambió desde la invitación.');
    if (!coach.invitationAcceptedAt) fail('failed-precondition', 'El coach debe aceptar una invitación antes de activarse.');
    if (coach.accountStatus === 'active' && subSnapshot.exists) {
      return { result: { coachUid, accountStatus: 'active', trialEndsAt: safeTimestamp(subSnapshot.data()?.trialEndsAt), alreadyActive: true } };
    }
    if (activeMemberships.size > TRIAL_LIMIT) fail('failed-precondition', 'El coach supera el límite inicial de cinco clientes para la prueba.');
    if (coach.accountStatus !== 'pending') fail('failed-precondition', 'La cuenta no está pendiente de activación.');
    if (subSnapshot.exists) fail('failed-precondition', 'El periodo comercial ya fue inicializado; requiere revisión administrativa.');
    const now = Timestamp.now();
    const trialEndsAt = Timestamp.fromMillis(now.toMillis() + TRIAL_MS);
    tx.update(accountRef(coachUid), {
      accountStatus: 'active', activatedAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp()
    });
    tx.create(subscriptionRef(coachUid), {
      status: 'trialing', planKey: 'trial', activeClientLimit: TRIAL_LIMIT,
      activeClientCount: activeMemberships.size, trialStartedAt: now, trialEndsAt,
      createdAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp()
    });
    tx.set(tenantRef(coachUid), { activeClientCount: activeMemberships.size, updatedAt: FieldValue.serverTimestamp() }, { merge: true });
    return { result: { coachUid, accountStatus: 'active', trialEndsAt: trialEndsAt.toDate().toISOString(), alreadyActive: false } };
  });
}

export async function suspendCoach(request: AdminRequest<{ coachUid: unknown; requestId: unknown }>) {
  const coachUid = requiredString(request.data.coachUid, 'coachUid');
  const key = requestId(request.data.requestId);
  return adminMutation(request, 'coach.suspended', coachUid, key, { coachUid }, async tx => {
    const snapshot = await tx.get(accountRef(coachUid));
    if (!snapshot.exists) fail('not-found', 'No se encontró la cuenta de coach.');
    const status = snapshot.data()?.accountStatus;
    if (status === 'closed') fail('failed-precondition', 'La cuenta está cerrada.');
    if (status !== 'suspended') {
      tx.update(accountRef(coachUid), {
        accountStatus: 'suspended', suspendedAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp()
      });
    }
    return { result: { coachUid, accountStatus: 'suspended' }, postCommit: 'revokeTokens', subjectUid: coachUid };
  });
}

export async function reactivateCoach(request: AdminRequest<{ coachUid: unknown; requestId: unknown }>) {
  const coachUid = requiredString(request.data.coachUid, 'coachUid');
  const key = requestId(request.data.requestId);
  return adminMutation(request, 'coach.reactivated', coachUid, key, { coachUid }, async tx => {
    const snapshot = await tx.get(accountRef(coachUid));
    if (!snapshot.exists) fail('not-found', 'No se encontró la cuenta de coach.');
    const status = snapshot.data()?.accountStatus;
    if (status === 'active') return { result: { coachUid, accountStatus: 'active', alreadyActive: true } };
    if (status !== 'suspended') fail('failed-precondition', 'Solo se puede reactivar una cuenta suspendida.');
    tx.update(accountRef(coachUid), {
      accountStatus: 'active', reactivatedAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp()
    });
    return { result: { coachUid, accountStatus: 'active', alreadyActive: false } };
  });
}

export async function revokeAdministrator(request: AdminRequest<{ adminUid: unknown; requestId: unknown }>) {
  const targetUid = requiredString(request.data.adminUid, 'adminUid');
  const key = requestId(request.data.requestId);
  const actorUid = authenticatedUid(request);
  if (targetUid === actorUid) fail('failed-precondition', 'No se permite revocar la propia cuenta administrativa.');
  return adminMutation(request, 'admin.revoked', targetUid, key, { targetUid }, async tx => {
    const targetRef = adminRef(targetUid);
    const targetSnapshot = await tx.get(targetRef);
    const activeQuery = db.collection('platformAdmins').where('active', '==', true);
    const activeAdmins = await tx.get(activeQuery);
    if (!targetSnapshot.exists || targetSnapshot.data()?.active !== true) {
      return { result: { adminUid: targetUid, active: false, alreadyRevoked: true }, postCommit: 'revokeTokens', subjectUid: targetUid };
    }
    if (activeAdmins.size <= 1) fail('failed-precondition', 'No se puede revocar al último administrador activo.');
    tx.update(targetRef, { active: false, revokedAt: FieldValue.serverTimestamp(), revokedBy: actorUid });
    return { result: { adminUid: targetUid, active: false, alreadyRevoked: false }, postCommit: 'revokeTokens', subjectUid: targetUid };
  });
}

export async function updateCommercialState(request: AdminRequest<{
  coachUid: unknown; status: unknown; planKey: unknown; validUntil?: unknown; requestId: unknown
}>) {
  const coachUid = requiredString(request.data.coachUid, 'coachUid');
  const status = requiredString(request.data.status, 'status', 32);
  const planKey = requiredString(request.data.planKey, 'planKey', 32);
  let periodEndsAt: Timestamp | undefined;
  if (status === 'active') {
    if (typeof request.data.validUntil !== 'string' || !Number.isFinite(Date.parse(request.data.validUntil))) {
      fail('invalid-argument', 'validUntil ISO es obligatorio para activar una suscripción.');
    }
    const validUntil = Date.parse(request.data.validUntil);
    if (validUntil <= Date.now() || validUntil > Date.now() + 5 * 365 * DAY_MS) {
      fail('invalid-argument', 'validUntil debe estar en el futuro y dentro de cinco años.');
    }
    periodEndsAt = Timestamp.fromMillis(validUntil);
  } else if (request.data.validUntil !== undefined) {
    fail('invalid-argument', 'validUntil solo se usa con estado active.');
  }
  const key = requestId(request.data.requestId);
  if (!SUBSCRIPTION_STATUSES.has(status) || !/^[a-z][a-z0-9_-]{0,31}$/.test(planKey)) {
    fail('invalid-argument', 'Estado comercial o plan inválido.');
  }
  if ((status === 'trialing') !== (planKey === 'trial')) {
    fail('failed-precondition', 'El plan trial solo corresponde al estado trialing.');
  }
  return adminMutation(request, 'subscription.status.updated', coachUid, key, { status, planKey, periodEndsAt: periodEndsAt?.toMillis() || null }, async tx => {
    const coachSnapshot = await tx.get(accountRef(coachUid));
    const subSnapshot = await tx.get(subscriptionRef(coachUid));
    const planSnapshot = await tx.get(db.doc(`subscriptionPlans/${planKey}`));
    const tenantSnapshot = await tx.get(tenantRef(coachUid));
    const memberships = await tx.get(db.collection(`coachTenants/${coachUid}/memberships`).where('status', '==', 'active'));
    if (!coachSnapshot.exists) fail('not-found', 'No se encontró la cuenta de coach.');
    if (planSnapshot.exists && planSnapshot.data()?.enabled === false && status !== 'canceled' && status !== 'expired') {
      fail('failed-precondition', 'El plan comercial está desactivado.');
    }
    const configuredLimit = planSnapshot.exists ? planSnapshot.data()?.maxActiveClients : PLAN_LIMITS[planKey];
    const graceDays = planSnapshot.exists ? planSnapshot.data()?.graceDays : 7;
    if (!Number.isSafeInteger(configuredLimit) || configuredLimit < 1 || configuredLimit > 100000
      || !Number.isInteger(graceDays) || graceDays < 0 || graceDays > 60) {
      fail('failed-precondition', 'El plan comercial no está configurado.');
    }
    const activeCount = memberships.size;
    if (status !== 'trialing' && configuredLimit < activeCount) {
      fail('failed-precondition', 'El límite solicitado es menor que los clientes activos actuales.');
    }
    if (status === 'trialing' && !subSnapshot.exists) {
      fail('failed-precondition', 'El periodo de prueba solo se inicia al activar la cuenta del coach.');
    }
    if (status === 'trialing' && subSnapshot.exists) {
      const end = subSnapshot.data()?.trialEndsAt;
      if (!(end instanceof Timestamp) || end.toMillis() <= Date.now()) {
        fail('failed-precondition', 'Un periodo de prueba vencido no se puede reiniciar manualmente.');
      }
    }
    const fields = {
      status, planKey, activeClientLimit: configuredLimit, graceDays,
      activeClientCount: activeCount,
      ...(status === 'past_due' ? { graceEndsAt: Timestamp.fromMillis(Date.now() + graceDays * DAY_MS) } : {}),
      ...(status === 'active' ? { periodEndsAt, graceEndsAt: FieldValue.delete() } : {}),
      updatedAt: FieldValue.serverTimestamp(), manuallyUpdatedBy: authenticatedUid(request)
    };
    tx.set(tenantRef(coachUid), { activeClientCount: activeCount, updatedAt: FieldValue.serverTimestamp() }, { merge: true });
    if (subSnapshot.exists) tx.update(subscriptionRef(coachUid), fields);
    else tx.create(subscriptionRef(coachUid), { ...fields, createdAt: FieldValue.serverTimestamp() });
    return { result: { coachUid, status, planKey, activeClientLimit: configuredLimit } };
  });
}

export async function reconcileActiveClientCount(request: AdminRequest<{ coachUid: unknown; requestId: unknown }>) {
  const coachUid = requiredString(request.data.coachUid, 'coachUid');
  const key = requestId(request.data.requestId);
  return adminMutation(request, 'subscription.client-count.reconciled', coachUid, key, { coachUid }, async tx => {
    const [account, tenant, subscription, memberships] = await Promise.all([
      tx.get(accountRef(coachUid)), tx.get(tenantRef(coachUid)), tx.get(subscriptionRef(coachUid)),
      tx.get(db.collection(`coachTenants/${coachUid}/memberships`).where('status', '==', 'active'))
    ]);
    if (!account.exists || !tenant.exists || !subscription.exists) fail('not-found', 'No se encontró la cuenta comercial del coach.');
    const activeClientCount = memberships.size;
    tx.set(tenantRef(coachUid), { activeClientCount, countReconciledAt: FieldValue.serverTimestamp() }, { merge: true });
    tx.set(subscriptionRef(coachUid), { activeClientCount, countReconciledAt: FieldValue.serverTimestamp() }, { merge: true });
    return { result: { coachUid, activeClientCount } };
  });
}

export async function configureSubscriptionPlan(request: AdminRequest<{
  planKey: unknown; maxActiveClients: unknown; graceDays: unknown; enabled?: unknown; requestId: unknown
}>) {
  const planKey = requiredString(request.data.planKey, 'planKey', 32);
  const maxActiveClients = Number(request.data.maxActiveClients);
  const graceDays = Number(request.data.graceDays);
  const enabled = request.data.enabled === undefined ? true : request.data.enabled;
  const key = requestId(request.data.requestId);
  if (!/^[a-z][a-z0-9_-]{0,31}$/.test(planKey)
    || !Number.isSafeInteger(maxActiveClients) || maxActiveClients < 1 || maxActiveClients > 100000
    || !Number.isInteger(graceDays) || graceDays < 0 || graceDays > 60 || typeof enabled !== 'boolean') {
    fail('invalid-argument', 'Configuración de plan inválida.');
  }
  if (planKey === 'trial' && (maxActiveClients !== TRIAL_LIMIT || graceDays !== 0 || !enabled)) {
    fail('failed-precondition', 'El plan de prueba conserva 30 días y cinco clientes.');
  }
  return adminMutation(request, 'subscription.plan.configured', planKey, key,
    { planKey, maxActiveClients, graceDays, enabled }, async tx => {
      const ref = db.doc(`subscriptionPlans/${planKey}`);
      const previous = await tx.get(ref);
      tx.set(ref, { planKey, maxActiveClients, graceDays, enabled, updatedAt: FieldValue.serverTimestamp() }, { merge: true });
      return { result: { planKey, maxActiveClients, graceDays, enabled, created: !previous.exists } };
    });
}

export async function listCoaches(request: AdminRequest<{ requestId: unknown; pageSize?: unknown; cursor?: unknown }>) {
  const actor = await requireAdmin(request);
  const key = requestId(request.data.requestId);
  const pageSize = request.data.pageSize === undefined ? 50 : Number(request.data.pageSize);
  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > 100) fail('invalid-argument', 'pageSize debe estar entre 1 y 100.');
  const cursor = request.data.cursor === undefined ? null : requiredString(request.data.cursor, 'cursor');
  let query = db.collection('coachAccounts').orderBy(FieldPath.documentId()).limit(pageSize + 1);
  if (cursor) query = query.startAfter(cursor);
  const snapshots = await query.get();
  await recordAdminRead(actor, 'admin.coaches.listed', key, { pageSize, cursor });
  const page = snapshots.docs.slice(0, pageSize);
  const rows = await Promise.all(page.map(async coachDoc => {
    const coach = coachDoc.data();
    const sub = (await subscriptionRef(coachDoc.id).get()).data();
    return {
      coachUid: coachDoc.id, email: coach.email || null, accountStatus: coach.accountStatus,
      createdAt: safeTimestamp(coach.createdAt), activatedAt: safeTimestamp(coach.activatedAt),
      subscriptionStatus: sub?.status || null, planKey: sub?.planKey || null,
      trialEndsAt: safeTimestamp(sub?.trialEndsAt),
      subscriptionEndsAt: safeTimestamp(sub?.periodEndsAt),
      graceEndsAt: safeTimestamp(sub?.graceEndsAt),
      activeClientLimit: Number.isSafeInteger(sub?.activeClientLimit) ? Number(sub?.activeClientLimit) : null
    };
  }));
  return { coaches: rows, nextCursor: snapshots.docs.length > pageSize ? page.at(-1)?.id || null : null };
}

export async function listActiveClientCounts(request: AdminRequest<{ requestId: unknown }>) {
  const actor = await requireAdmin(request);
  const key = requestId(request.data.requestId);
  const [coaches, memberships] = await Promise.all([
    db.collection('coachAccounts').where('accountStatus', '==', 'active').get(),
    db.collectionGroup('memberships').where('status', '==', 'active').get()
  ]);
  const activeCoachIds = new Set(coaches.docs.map(doc => doc.id));
  const counts = new Map<string, number>();
  for (const membership of memberships.docs) {
    const coachUid = membership.ref.parent.parent?.id;
    if (coachUid && activeCoachIds.has(coachUid)) counts.set(coachUid, (counts.get(coachUid) || 0) + 1);
  }
  await recordAdminRead(actor, 'admin.active-client-counts.listed', key, {});
  return {
    coaches: coaches.docs.map(doc => ({ coachUid: doc.id, activeClientCount: counts.get(doc.id) || 0 }))
  };
}

export async function listSubscriptionPlans(request: AdminRequest<{ requestId: unknown }>) {
  const actor = await requireAdmin(request);
  const key = requestId(request.data.requestId);
  const snapshot = await db.collection('subscriptionPlans').orderBy(FieldPath.documentId()).limit(100).get();
  await recordAdminRead(actor, 'admin.subscription-plans.listed', key, {});
  const plans = new Map<string, { planKey: string; maxActiveClients: number | null; graceDays: number | null; enabled: boolean }>([
    ['trial', { planKey: 'trial', maxActiveClients: TRIAL_LIMIT, graceDays: 0, enabled: true }],
    ['starter', { planKey: 'starter', maxActiveClients: PLAN_LIMITS.starter, graceDays: 7, enabled: true }],
    ['plus', { planKey: 'plus', maxActiveClients: PLAN_LIMITS.plus, graceDays: 7, enabled: true }]
  ]);
  for (const doc of snapshot.docs) {
      const plan = doc.data();
      plans.set(doc.id, {
        planKey: doc.id,
        maxActiveClients: Number.isSafeInteger(plan.maxActiveClients) ? plan.maxActiveClients : null,
        graceDays: Number.isInteger(plan.graceDays) ? plan.graceDays : null,
        enabled: plan.enabled === true
      });
  }
  return { plans: [...plans.values()] };
}

export async function listAdminAudit(request: AdminRequest<{ requestId: unknown; pageSize?: unknown }>) {
  const actor = await requireAdmin(request);
  const key = requestId(request.data.requestId);
  const pageSize = request.data.pageSize === undefined ? 50 : Number(request.data.pageSize);
  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > 100) {
    fail('invalid-argument', 'pageSize debe estar entre 1 y 100.');
  }
  const snapshot = await db.collection('adminAudit').orderBy('occurredAt', 'desc').limit(pageSize).get();
  await recordAdminRead(actor, 'admin.audit.listed', key, { pageSize });
  return {
    events: snapshot.docs.map(doc => {
      const event = doc.data();
      return {
        eventId: doc.id,
        actorUid: typeof event.actorUid === 'string' ? event.actorUid : null,
        action: typeof event.action === 'string' ? event.action : 'unknown',
        subjectUid: typeof event.subjectUid === 'string' ? event.subjectUid : null,
        result: typeof event.result === 'string' ? event.result : null,
        occurredAt: safeTimestamp(event.occurredAt)
      };
    })
  };
}

export function emulatorProvisioningAllowed(): boolean {
  return process.env.GCLOUD_PROJECT === 'demo-reps'
    && !!process.env.FIRESTORE_EMULATOR_HOST
    && !!process.env.FIREBASE_AUTH_EMULATOR_HOST;
}

export async function bootstrapInitialAdmin(uidInput: unknown) {
  if (!emulatorProvisioningAllowed()) fail('failed-precondition', 'Bootstrap inicial permitido solo con emuladores locales demo-reps.');
  const uid = requiredString(uidInput, 'uid');
  const identity = await verifiedIdentity(uid);
  const targetRef = adminRef(uid);
  const auditRef = db.doc('adminAudit/bootstrap-initial-admin');
  return db.runTransaction(async tx => {
    const existing = await tx.get(db.collection('platformAdmins'));
    const target = await tx.get(targetRef);
    if (target.exists && target.data()?.active === true && target.data()?.emailNormalized === identity.emailNormalized) {
      return { adminUid: uid, active: true, alreadyProvisioned: true };
    }
    if (!existing.empty) fail('already-exists', 'Ya existe un administrador; bootstrap inicial denegado.');
    tx.create(targetRef, {
      active: true, email: identity.email, emailNormalized: identity.emailNormalized,
      createdAt: FieldValue.serverTimestamp(), provisionedBy: 'local-emulator-bootstrap'
    });
    tx.create(auditRef, {
      actorUid: 'local-emulator-bootstrap', action: 'admin.initial.provisioned',
      subjectUid: uid, occurredAt: FieldValue.serverTimestamp()
    });
    return { adminUid: uid, active: true, alreadyProvisioned: false };
  });
}
