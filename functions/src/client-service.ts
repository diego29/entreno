import { createHash, randomBytes } from 'node:crypto';
import { FieldValue, Timestamp, type Transaction } from 'firebase-admin/firestore';
import { HttpsError, type CallableRequest } from 'firebase-functions/v2/https';
import { auth, db } from './firebase';

const HOUR_MS = 60 * 60 * 1000;
const DAY_MS = 24 * HOUR_MS;
const DEFAULT_TRIAL_LIMIT = 5;
const DEFAULT_INVITE_HOURS = 48;
const ATTEMPT_WINDOW_MS = 15 * 60 * 1000;
const MAX_REDEEM_ATTEMPTS = 10;
const DEFAULT_PLAN_LIMITS: Record<string, number> = { trial: 5, starter: 10, plus: 25 };

type RequestData = Record<string, unknown>;
type ClientRequest = { auth?: { uid: string; token: Record<string, unknown> } | null; data: RequestData };
type ClientIdentity = { uid: string; email: string | null; anonymous: boolean; provider: string };

const hash = (value: string) => createHash('sha256').update(value).digest('hex');
const invitationRef = (id: string) => db.doc(`invitations/${id}`);
const accountRef = (uid: string) => db.doc(`coachAccounts/${uid}`);
const tenantRef = (uid: string) => db.doc(`coachTenants/${uid}`);
const subscriptionRef = (uid: string) => db.doc(`subscriptions/${uid}`);
const membershipRef = (coachUid: string, personId: string) => db.doc(`coachTenants/${coachUid}/memberships/${personId}`);
const identityRef = (uid: string) => db.doc(`authIdentityMap/${uid}`);
const personRef = (personId: string) => db.doc(`people/${personId}`);

function fail(code: ConstructorParameters<typeof HttpsError>[0], message: string): never {
  throw new HttpsError(code, message);
}

function required(value: unknown, name: string, max = 128): string {
  if (typeof value !== 'string' || !value.trim() || value.trim().length > max) {
    return fail('invalid-argument', `${name} inválido.`);
  }
  return value.trim();
}

function requestId(value: unknown): string {
  const id = required(value, 'requestId');
  if (!/^[A-Za-z0-9_-]{8,128}$/.test(id)) fail('invalid-argument', 'requestId inválido.');
  return id;
}

async function clientIdentity(request: ClientRequest): Promise<ClientIdentity> {
  const uid = request.auth?.uid;
  if (!uid) fail('unauthenticated', 'Se requiere una sesión autenticada.');
  let user;
  try { user = await auth.getUser(uid); }
  catch { return fail('unauthenticated', 'No se pudo verificar la identidad.'); }
  const token = request.auth?.token || {};
  const tokenEmail = typeof token.email === 'string' ? token.email.trim().toLowerCase() : '';
  const email = user.email?.trim().toLowerCase() || null;
  if (user.disabled || (email && (!user.emailVerified || token.email_verified !== true || email !== tokenEmail))) {
    fail('permission-denied', 'La identidad autenticada no está verificada.');
  }
  const provider = (token.firebase as { sign_in_provider?: string } | undefined)?.sign_in_provider || 'unknown';
  return { uid, email, anonymous: provider === 'anonymous', provider };
}

function operationRef(uid: string, request: string) {
  return db.doc(`clientOperations/${hash(`${uid}:${request}`)}`);
}

async function consumeAttempt(uid: string): Promise<void> {
  const window = Math.floor(Date.now() / ATTEMPT_WINDOW_MS);
  const ref = db.doc(`invitationAttempts/${hash(uid)}`);
  await db.runTransaction(async tx => {
    const snap = await tx.get(ref);
    const savedWindow = Number(snap.data()?.window || 0);
    const currentWindow = Math.max(window, savedWindow);
    const count = savedWindow === currentWindow ? Number(snap.data()?.count || 0) : 0;
    if (count >= MAX_REDEEM_ATTEMPTS) fail('resource-exhausted', 'Demasiados intentos. Intenta más tarde.');
    tx.set(ref, { uidHash: hash(uid), window: currentWindow, count: count + 1, updatedAt: FieldValue.serverTimestamp() });
  });
}

function entitlementLimit(subscription: FirebaseFirestore.DocumentData, plan: FirebaseFirestore.DocumentData | undefined): number {
  if (plan?.enabled === false) fail('failed-precondition', 'El plan no está disponible.');
  if (subscription.status === 'trialing') return DEFAULT_TRIAL_LIMIT;
  const planKey = subscription.planKey;
  const configured = plan?.maxActiveClients ?? DEFAULT_PLAN_LIMITS[planKey];
  if (!Number.isSafeInteger(configured) || configured < 1 || configured > 100000) {
    fail('failed-precondition', 'El límite del plan no está configurado.');
  }
  return configured;
}

function assertEntitled(account: FirebaseFirestore.DocumentData | undefined,
  subscription: FirebaseFirestore.DocumentData | undefined, now: number): void {
  if (account?.accountStatus !== 'active') fail('failed-precondition', 'La cuenta del entrenador no está activa.');
  if (!subscription) fail('failed-precondition', 'El entrenador no tiene una suscripción activa.');
  if (subscription.status === 'trialing'
    && subscription.trialEndsAt instanceof Timestamp && subscription.trialEndsAt.toMillis() > now) return;
  if (subscription.status === 'active'
    && subscription.periodEndsAt instanceof Timestamp && subscription.periodEndsAt.toMillis() > now) return;
  if (subscription.status === 'past_due'
    && subscription.graceEndsAt instanceof Timestamp && subscription.graceEndsAt.toMillis() > now) return;
  fail('failed-precondition', 'La suscripción del entrenador no permite nuevas altas.');
}

async function activeMembershipCount(tx: Transaction, coachUid: string): Promise<number> {
  const tenant = await tx.get(tenantRef(coachUid));
  const recorded = tenant.data()?.activeClientCount;
  if (Number.isSafeInteger(recorded) && recorded >= 0) return recorded;
  // Bootstrap old tenants once; after this transaction every membership mutation
  // locks and updates this tenant counter atomically.
  const query = db.collection(`coachTenants/${coachUid}/memberships`).where('status', '==', 'active');
  const result = await tx.get(query);
  return result.size;
}

function auditRef(uid: string, request: string) {
  return db.doc(`adminAudit/${hash(`client:${uid}:${request}`)}`);
}

export async function inviteClient(request: CallableRequest<RequestData>) {
  const actor = await clientIdentity(request as ClientRequest);
  const coachUid = actor.uid;
  const key = requestId(request.data.requestId);
  const hoursValue = request.data.expiresInHours === undefined ? DEFAULT_INVITE_HOURS : Number(request.data.expiresInHours);
  if (!Number.isInteger(hoursValue) || hoursValue < 1 || hoursValue > DEFAULT_INVITE_HOURS) {
    fail('invalid-argument', 'expiresInHours debe estar entre 1 y 48.');
  }
  const token = randomBytes(32).toString('base64url');
  const invitationId = hash(token);
  const expiresAt = Timestamp.fromMillis(Date.now() + hoursValue * HOUR_MS);
  const opRef = operationRef(coachUid, key);
  const inviteDoc = invitationRef(invitationId);
  const audit = auditRef(coachUid, key);
  const result = await db.runTransaction(async tx => {
    const [op, account, subscription, tenant] = await Promise.all([
      tx.get(opRef), tx.get(accountRef(coachUid)), tx.get(subscriptionRef(coachUid)),
      tx.get(tenantRef(coachUid))
    ]);
    if (op.exists) {
      const old = op.data()!;
      if (old.action !== 'client.invitation.created' || old.expiresInHours !== hoursValue) {
        fail('already-exists', 'requestId ya fue utilizado.');
      }
      return { invitationId: old.invitationId as string, expiresAt: old.expiresAt as string, replayed: true };
    }
    assertEntitled(account.data(), subscription.data(), Date.now());
    const plan = await tx.get(db.doc(`subscriptionPlans/${subscription.data()!.planKey || 'trial'}`));
    const count = await activeMembershipCount(tx, coachUid);
    const max = entitlementLimit(subscription.data()!, plan.data());
    if (count >= max) fail('resource-exhausted', 'Se alcanzó el límite de clientes activos.');
    tx.set(tenantRef(coachUid), { activeClientCount: count, updatedAt: FieldValue.serverTimestamp() }, { merge: true });
    tx.create(inviteDoc, {
      kind: 'client', coachUid, status: 'pending', expiresAt,
      createdBy: coachUid, createdAt: FieldValue.serverTimestamp()
    });
    tx.create(opRef, { action: 'client.invitation.created', invitationId, expiresAt: expiresAt.toDate().toISOString(), expiresInHours: hoursValue, createdAt: FieldValue.serverTimestamp() });
    tx.create(audit, { actorUid: coachUid, action: 'client.invitation.created', subjectHash: invitationId, occurredAt: FieldValue.serverTimestamp() });
    return { invitationId, expiresAt: expiresAt.toDate().toISOString(), replayed: false };
  });
  // Only the first call returns the bearer secret. Retries never persist or reproduce it.
  return { ...result, invitationToken: result.replayed ? null : token };
}

export async function revokeClientInvitation(request: CallableRequest<RequestData>) {
  const actor = await clientIdentity(request as ClientRequest);
  const coachUid = actor.uid;
  const key = requestId(request.data.requestId);
  const invitationId = required(request.data.invitationId, 'invitationId', 64);
  if (!/^[a-f0-9]{64}$/.test(invitationId)) fail('invalid-argument', 'invitationId inválido.');
  const opRef = operationRef(coachUid, key);
  return db.runTransaction(async tx => {
    const [op, invite] = await Promise.all([tx.get(opRef), tx.get(invitationRef(invitationId))]);
    if (op.exists) {
      if (op.data()?.action !== 'client.invitation.revoked' || op.data()?.invitationId !== invitationId) fail('already-exists', 'requestId ya fue utilizado.');
      return { invitationId, revoked: true, replayed: true };
    }
    if (!invite.exists || invite.data()?.kind !== 'client' || invite.data()?.coachUid !== coachUid) fail('not-found', 'No se encontró la invitación.');
    if (invite.data()?.status === 'accepted') fail('failed-precondition', 'La invitación ya fue canjeada; revoca la membresía del cliente.');
    if (invite.data()?.status === 'pending') tx.update(invitationRef(invitationId), { status: 'revoked', revokedAt: FieldValue.serverTimestamp(), revokedBy: coachUid });
    tx.create(opRef, { action: 'client.invitation.revoked', invitationId, createdAt: FieldValue.serverTimestamp() });
    tx.create(auditRef(coachUid, key), { actorUid: coachUid, action: 'client.invitation.revoked', subjectHash: invitationId, occurredAt: FieldValue.serverTimestamp() });
    return { invitationId, revoked: true, replayed: false };
  });
}

export async function redeemClientInvitation(request: CallableRequest<RequestData>) {
  const identity = await clientIdentity(request as ClientRequest);
  const key = requestId(request.data.requestId);
  const token = required(request.data.invitationToken, 'invitationToken', 64);
  if (!/^[A-Za-z0-9_-]{40,64}$/.test(token)) fail('permission-denied', 'La invitación no es válida.');
  const shareHistory = request.data.shareHistory === true;
  await consumeAttempt(identity.uid);
  if (!shareHistory) fail('failed-precondition', 'El cliente debe aceptar explícitamente compartir su historial con el entrenador.');
  const invitationId = hash(token);
  const inviteDoc = invitationRef(invitationId);
  const opRef = operationRef(identity.uid, key);
  const newPersonId = `p_${randomBytes(18).toString('base64url')}`;
  const candidatePerson = personRef(newPersonId);
  return db.runTransaction(async tx => {
    const [operation, invite, identitySnap] = await Promise.all([
      tx.get(opRef), tx.get(inviteDoc), tx.get(identityRef(identity.uid))
    ]);
    if (operation.exists) {
      const old = operation.data()!;
      if (old.action !== 'client.invitation.redeemed' || old.invitationId !== invitationId || old.shareHistory !== shareHistory) fail('already-exists', 'requestId ya fue utilizado.');
      return { personId: old.personId as string, coachUid: old.coachUid as string, replayed: true };
    }
    if (!invite.exists || invite.data()?.kind !== 'client' || invite.data()?.status !== 'pending') fail('permission-denied', 'La invitación no está disponible.');
    const inviteData = invite.data()!;
    if (!(inviteData.expiresAt instanceof Timestamp) || inviteData.expiresAt.toMillis() <= Date.now()) fail('deadline-exceeded', 'La invitación venció.');
    const coachUid = required(inviteData.coachUid, 'coachUid');
    const [account, subscription, tenant] = await Promise.all([
      tx.get(accountRef(coachUid)), tx.get(subscriptionRef(coachUid)), tx.get(tenantRef(coachUid))
    ]);
    assertEntitled(account.data(), subscription.data(), Date.now());
    const plan = await tx.get(db.doc(`subscriptionPlans/${subscription.data()!.planKey || 'trial'}`));
    let personId: string;
    let personSnapshot: FirebaseFirestore.DocumentSnapshot | null = null;
    if (identitySnap.exists) {
      personId = required(identitySnap.data()?.personId, 'personId');
      personSnapshot = await tx.get(personRef(personId));
      if (!personSnapshot.exists || identitySnap.data()?.status !== 'active') fail('failed-precondition', 'La identidad de cliente no es válida.');
    } else {
      personId = newPersonId;
      personSnapshot = await tx.get(candidatePerson);
      if (personSnapshot.exists) fail('aborted', 'No se pudo crear la identidad; vuelve a intentar.');
    }
    const person = personSnapshot.data() || {};
    const priorCoachUid = typeof person.activeCoachUid === 'string' ? person.activeCoachUid : null;
    if (priorCoachUid && priorCoachUid !== coachUid && !shareHistory) fail('failed-precondition', 'Debes autorizar explícitamente compartir el historial para cambiar de entrenador.');
    const destinationMembership = membershipRef(coachUid, personId);
    const [destination, priorMembership] = await Promise.all([
      tx.get(destinationMembership), priorCoachUid && priorCoachUid !== coachUid ? tx.get(membershipRef(priorCoachUid, personId)) : Promise.resolve(null)
    ]);
    if (destination.exists && destination.data()?.status === 'active') {
      fail('already-exists', 'El cliente ya tiene una membresía activa con este entrenador.');
    }
    const count = await activeMembershipCount(tx, coachUid);
    const max = entitlementLimit(subscription.data()!, plan.data());
    if (count >= max) fail('resource-exhausted', 'Se alcanzó el límite de clientes activos.');
    const oldMembership = priorMembership;
    const oldCount = oldMembership?.exists && oldMembership.data()?.status === 'active'
      ? await activeMembershipCount(tx, priorCoachUid!) : 0;
    if (oldMembership?.exists && oldMembership.data()?.status === 'active') {
      tx.update(membershipRef(priorCoachUid!, personId), { status: 'transferred', transferredAt: FieldValue.serverTimestamp(), transferredTo: coachUid, historyShared: true });
      tx.set(tenantRef(priorCoachUid!), { activeClientCount: Math.max(0, oldCount - 1), updatedAt: FieldValue.serverTimestamp() }, { merge: true });
    }
    const now = FieldValue.serverTimestamp();
    if (identitySnap.exists) {
      tx.update(personRef(personId), { activeCoachUid: coachUid, updatedAt: now });
    } else {
      tx.create(personRef(personId), { activeCoachUid: coachUid, createdAt: now, updatedAt: now, identityState: identity.anonymous ? 'anonymous' : 'verified' });
      tx.create(identityRef(identity.uid), { personId, status: 'active', provider: identity.provider, email: identity.email, createdAt: now });
    }
    tx.set(destinationMembership, {
      personId, status: 'active', consentedAt: now, consentedByUid: identity.uid,
      historyShared: shareHistory,
      createdAt: now, updatedAt: now
    });
    tx.update(inviteDoc, { status: 'accepted', acceptedByUid: identity.uid, personId, acceptedAt: now });
    tx.set(tenantRef(coachUid), { activeClientCount: count + 1, updatedAt: now }, { merge: true });
    tx.set(subscriptionRef(coachUid), { activeClientCount: count + 1, updatedAt: now }, { merge: true });
    tx.create(opRef, { action: 'client.invitation.redeemed', invitationId, coachUid, personId, shareHistory, createdAt: now });
    tx.create(auditRef(identity.uid, key), { actorUid: identity.uid, action: priorCoachUid ? 'client.coach.transferred' : 'client.invitation.redeemed', subjectHash: hash(personId), coachUid, previousCoachUid: priorCoachUid, historyShared: shareHistory, occurredAt: now });
    return { personId, coachUid, replayed: false };
  });
}

export async function archiveClient(request: CallableRequest<RequestData>) {
  return changeMembershipState(request, 'archived');
}

export async function reactivateClient(request: CallableRequest<RequestData>) {
  return changeMembershipState(request, 'active');
}

async function changeMembershipState(request: CallableRequest<RequestData>, target: 'active' | 'archived') {
  const actor = await clientIdentity(request as ClientRequest);
  const coachUid = actor.uid;
  const personId = required(request.data.personId, 'personId');
  const key = requestId(request.data.requestId);
  const memberRef = membershipRef(coachUid, personId);
  const opRef = operationRef(coachUid, key);
  return db.runTransaction(async tx => {
    const [op, account, subscription, tenant, member] = await Promise.all([
      tx.get(opRef), tx.get(accountRef(coachUid)), tx.get(subscriptionRef(coachUid)),
      tx.get(tenantRef(coachUid)), tx.get(memberRef)
    ]);
    if (op.exists) {
      if (op.data()?.action !== `client.${target}` || op.data()?.personId !== personId) fail('already-exists', 'requestId ya fue utilizado.');
      return { personId, status: target, replayed: true };
    }
    assertEntitled(account.data(), subscription.data(), Date.now());
    const plan = await tx.get(db.doc(`subscriptionPlans/${subscription.data()!.planKey || 'trial'}`));
    if (!member.exists) fail('not-found', 'No se encontró la membresía.');
    const previous = member.data()?.status;
    if (previous !== 'active' && previous !== 'archived') fail('failed-precondition', 'Estado de membresía no válido.');
    if (previous !== target) {
      const count = await activeMembershipCount(tx, coachUid);
      if (target === 'active') {
        const max = entitlementLimit(subscription.data()!, plan.data());
        if (count >= max) fail('resource-exhausted', 'No hay cupo disponible para reactivar al cliente.');
      }
      const nextCount = target === 'active' ? count + 1 : Math.max(0, count - 1);
      tx.update(memberRef, { status: target, updatedAt: FieldValue.serverTimestamp(), ...(target === 'archived' ? { archivedAt: FieldValue.serverTimestamp() } : { reactivatedAt: FieldValue.serverTimestamp() }) });
      tx.set(tenantRef(coachUid), { activeClientCount: nextCount, updatedAt: FieldValue.serverTimestamp() }, { merge: true });
      tx.set(subscriptionRef(coachUid), { activeClientCount: nextCount, updatedAt: FieldValue.serverTimestamp() }, { merge: true });
    }
    tx.create(opRef, { action: `client.${target}`, personId, createdAt: FieldValue.serverTimestamp() });
    tx.create(auditRef(coachUid, key), { actorUid: coachUid, action: `client.${target}`, subjectHash: hash(personId), occurredAt: FieldValue.serverTimestamp() });
    return { personId, status: target, replayed: false };
  });
}

export async function makeClientIndependent(request: CallableRequest<RequestData>) {
  const actor = await clientIdentity(request as ClientRequest);
  const personId = required(request.data.personId, 'personId');
  const key = requestId(request.data.requestId);
  const mapRef = identityRef(actor.uid);
  const pRef = personRef(personId);
  const opRef = operationRef(actor.uid, key);
  return db.runTransaction(async tx => {
    const [op, identitySnap, personSnap] = await Promise.all([tx.get(opRef), tx.get(mapRef), tx.get(pRef)]);
    if (op.exists) {
      if (op.data()?.action !== 'client.independent' || op.data()?.personId !== personId) fail('already-exists', 'requestId ya fue utilizado.');
      return { personId, independent: true, replayed: true };
    }
    if (!identitySnap.exists || identitySnap.data()?.status !== 'active' || identitySnap.data()?.personId !== personId || !personSnap.exists) fail('permission-denied', 'No tienes acceso a esta identidad.');
    const coachUid = personSnap.data()?.activeCoachUid;
    if (typeof coachUid === 'string') {
      const memberRef = membershipRef(coachUid, personId);
      const [member, tenant] = await Promise.all([tx.get(memberRef), tx.get(tenantRef(coachUid))]);
      if (member.exists && member.data()?.status === 'active') {
        const count = await activeMembershipCount(tx, coachUid);
        const nextCount = Math.max(0, count - 1);
        tx.update(memberRef, { status: 'revoked', revokedAt: FieldValue.serverTimestamp(), revokedByUid: actor.uid });
        tx.set(tenantRef(coachUid), { activeClientCount: nextCount, updatedAt: FieldValue.serverTimestamp() }, { merge: true });
        tx.set(subscriptionRef(coachUid), { activeClientCount: nextCount, updatedAt: FieldValue.serverTimestamp() }, { merge: true });
      }
      tx.update(pRef, { activeCoachUid: FieldValue.delete(), updatedAt: FieldValue.serverTimestamp() });
    }
    tx.create(opRef, { action: 'client.independent', personId, createdAt: FieldValue.serverTimestamp() });
    tx.create(auditRef(actor.uid, key), { actorUid: actor.uid, action: 'client.independent', subjectHash: hash(personId), coachUid: coachUid || null, occurredAt: FieldValue.serverTimestamp() });
    return { personId, independent: true, replayed: false };
  });
}

export async function reconcileClientCountsForCoach(coachUid: string): Promise<number> {
  return db.runTransaction(async tx => {
    const [tenant, subscription, members] = await Promise.all([
      tx.get(tenantRef(coachUid)), tx.get(subscriptionRef(coachUid)),
      tx.get(db.collection(`coachTenants/${coachUid}/memberships`).where('status', '==', 'active'))
    ]);
    if (!tenant.exists || !subscription.exists) fail('not-found', 'No se encontró el tenant o la suscripción.');
    const total = members.size;
    tx.set(tenantRef(coachUid), { activeClientCount: total, countReconciledAt: FieldValue.serverTimestamp() }, { merge: true });
    tx.set(subscriptionRef(coachUid), { activeClientCount: total, countReconciledAt: FieldValue.serverTimestamp() }, { merge: true });
    return total;
  });
}
