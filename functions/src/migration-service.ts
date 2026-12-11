import { createHash } from 'node:crypto';
import { FieldPath, FieldValue, Timestamp, type DocumentData, type DocumentSnapshot } from 'firebase-admin/firestore';
import { auth, db } from './firebase';

export const MIGRATION_SCHEMA_VERSION = 1;
const DEFAULT_PAGE_SIZE = 40;
const MAX_PAGE_SIZE = 100;
const MIGRATION_FLAGS_PATH = 'migrationControl/multicoach';

const PHASES = [
  'clients', 'profiles', 'links', 'sessions', 'logs', 'live', 'privateNotes',
  'library', 'templates', 'media', 'coachProfile'
] as const;
type Phase = typeof PHASES[number];
type MigrationOptions = { legacyCoachUid: string; runId: string; pageSize?: number; maxPages?: number };
type PhaseCursor = Record<string, string | null>;

const hash = (value: string) => createHash('sha256').update(value).digest('hex');
const personIdFor = (legacyClientId: string) => `p_${hash(`reps-legacy-person-v1:${legacyClientId}`).slice(0, 32)}`;
const legacyMapRef = (clientId: string) => db.doc(`legacyIdentityMap/${clientId}`);
const identityMapRef = (uid: string) => db.doc(`authIdentityMap/${uid}`);
const peopleRef = (personId: string) => db.doc(`people/${personId}`);
const runRef = (runId: string) => db.doc(`migrationRuns/${runId}`);
const targetManifestCollection = (runId: string) => db.collection(`migrationRuns/${runId}/targets`);
const errorCollection = (runId: string) => db.collection(`migrationRuns/${runId}/errors`);

function fail(message: string): never { throw new Error(message); }

export function assertDemoMigrationEnvironment(): void {
  if (process.env.GCLOUD_PROJECT !== 'demo-reps'
    || !process.env.FIRESTORE_EMULATOR_HOST
    || !process.env.FIREBASE_AUTH_EMULATOR_HOST) {
    fail('La migración solo puede ejecutarse con Auth y Firestore Emulator y GCLOUD_PROJECT=demo-reps.');
  }
}

function validOptions(options: MigrationOptions): Required<MigrationOptions> {
  assertDemoMigrationEnvironment();
  if (!/^[A-Za-z0-9_-]{1,64}$/.test(options.runId)) fail('runId inválido.');
  if (!/^[A-Za-z0-9_-]{1,128}$/.test(options.legacyCoachUid)) fail('legacyCoachUid inválido.');
  const pageSize = options.pageSize ?? DEFAULT_PAGE_SIZE;
  const maxPages = options.maxPages ?? Number.MAX_SAFE_INTEGER;
  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > MAX_PAGE_SIZE) fail(`pageSize debe estar entre 1 y ${MAX_PAGE_SIZE}.`);
  if (!Number.isInteger(maxPages) || maxPages < 1) fail('maxPages debe ser un entero positivo.');
  return { ...options, pageSize, maxPages };
}

function canonical(value: unknown): unknown {
  if (value instanceof Timestamp) return { __firestoreType: 'timestamp', seconds: value.seconds, nanoseconds: value.nanoseconds };
  if (value instanceof Date) return { __firestoreType: 'date', milliseconds: value.getTime() };
  if (value === null || typeof value !== 'object') return value;
  if (Array.isArray(value)) return value.map(canonical);
  const result: Record<string, unknown> = {};
  for (const key of Object.keys(value as Record<string, unknown>).sort()) {
    const item = (value as Record<string, unknown>)[key];
    if (item !== undefined) result[key] = canonical(item);
  }
  return result;
}

function digest(value: unknown): string { return hash(JSON.stringify(canonical(value))); }

function removeMigrationMetadata(data: DocumentData): DocumentData {
  const copy = { ...data };
  delete copy.migrationRunId;
  delete copy.migrationFingerprint;
  delete copy.migrationSchemaVersion;
  delete copy.migrationSourceHash;
  return copy;
}

function normalizeSourceId(value: unknown): string | null {
  return typeof value === 'string' && value.length > 0 && !value.includes('/') ? value : null;
}

function collectionFor(phase: Phase) {
  const names: Record<Exclude<Phase, 'coachProfile'>, string> = {
    clients: 'clients', profiles: 'perfiles', links: 'links', sessions: 'sessions',
    logs: 'logs', live: 'live', privateNotes: 'privnotes', library: 'library',
    templates: 'templates', media: 'media'
  };
  return phase === 'coachProfile' ? null : db.collection(names[phase]);
}

function targetPath(phase: Phase, coachUid: string, personId: string, sourceId: string): string | null {
  switch (phase) {
    case 'clients': return null;
    case 'profiles': return `trainingProfiles/${personId}`;
    case 'sessions': return `trainingRecords/${personId}/sessions/${sourceId}`;
    case 'logs': return `trainingRecords/${personId}/logs/${sourceId}`;
    case 'live': return `trainingRecords/${personId}/sessions/legacy-live-${sourceId}`;
    case 'privateNotes': return `coachTenants/${coachUid}/privateNotes/${personId}`;
    default: return null;
  }
}

function planFields(client: DocumentData): DocumentData {
  const keys = [
    'routine', 'moves', 'patternPrefs', 'tplPrefs', 'progMode', 'progDec', 'progReset',
    'deloadWeeks', 'deloadSkip', 'deloadAuto', 'deloadManual'
  ];
  return Object.fromEntries(keys.filter(key => client[key] !== undefined).map(key => [key, client[key]]));
}

function profileFields(profile: DocumentData | undefined, client: DocumentData): DocumentData {
  const result: DocumentData = profile ? { ...profile } : {};
  if (client.quiz !== undefined) result.legacyQuiz = client.quiz;
  if (client.perfil !== undefined) result.legacyEmbeddedProfile = client.perfil;
  return result;
}

function identityFields(client: DocumentData, legacyClientId: string): DocumentData {
  const result: DocumentData = { legacyClientId };
  for (const key of ['name', 'age', 'anim', 'goal', 'note', 'createdAt']) {
    if (client[key] !== undefined) result[key === 'name' ? 'displayName' : key] = client[key];
  }
  return result;
}

function sourceFingerprint(snapshot: DocumentSnapshot): string {
  return digest({ path: snapshot.ref.path, data: snapshot.data() || {} });
}

function targetManifestId(sourcePath: string, targetPathValue: string): string {
  return hash(`${sourcePath}\n${targetPathValue}`);
}

async function upsertTarget(runId: string, sourcePath: string, targetPathValue: string, payload: DocumentData, sourceHash: string) {
  const ref = db.doc(targetPathValue);
  const manifestRef = targetManifestCollection(runId).doc(targetManifestId(sourcePath, targetPathValue));
  const targetFingerprint = digest(payload);
  return db.runTransaction(async tx => {
    const [target, manifest] = await Promise.all([tx.get(ref), tx.get(manifestRef)]);
    if (manifest.exists && manifest.data()?.targetPath !== targetPathValue) fail('Colisión de checkpoint de migración.');
    if (target.exists) {
      const current = removeMigrationMetadata(target.data()!);
      if (digest(current) !== targetFingerprint) fail(`target_conflict:${hash(targetPathValue).slice(0, 16)}`);
      if (!manifest.exists) tx.create(manifestRef, {
        sourceHash, targetPath: targetPathValue, targetFingerprint,
        createdByRun: false, status: 'preexisting', recordedAt: FieldValue.serverTimestamp()
      });
      return { created: false, same: true };
    }
    const tagged = {
      ...payload,
      migrationRunId: runId,
      migrationFingerprint: targetFingerprint,
      migrationSourceHash: sourceHash,
      migrationSchemaVersion: MIGRATION_SCHEMA_VERSION
    };
    tx.create(ref, tagged);
    if (manifest.exists && manifest.data()?.createdByRun === true) {
      // A prior partial attempt cannot commit a target without its manifest because both share one transaction.
      fail('Checkpoint inconsistente: manifest creado sin documento destino.');
    }
    tx.create(manifestRef, {
      sourceHash, targetPath: targetPathValue, targetFingerprint,
      createdByRun: true, status: 'created', recordedAt: FieldValue.serverTimestamp()
    });
    return { created: true, same: false };
  });
}

async function recordError(runId: string, phase: string, sourceId: string, code: string): Promise<void> {
  // One opaque error checkpoint per source path: retries can remove the exact
  // stale error without storing legacy IDs or scanning unrelated errors.
  const errorId = hash(`${phase}:${sourceId}`);
  await errorCollection(runId).doc(errorId).set({
    phase, sourceHash: hash(sourceId), code: code.slice(0, 80),
    occurredAt: FieldValue.serverTimestamp()
  }, { merge: true });
}

async function clearError(runId: string, phase: string, sourceId: string): Promise<void> {
  await errorCollection(runId).doc(hash(`${phase}:${sourceId}`)).delete();
}

async function ensureLegacyCoach(coachUid: string): Promise<void> {
  const [legacy, account, tenant] = await Promise.all([
    db.doc('meta/trainer').get(), db.doc(`coachAccounts/${coachUid}`).get(), db.doc(`coachTenants/${coachUid}`).get()
  ]);
  if (!legacy.exists || legacy.data()?.uid !== coachUid) fail('meta/trainer no coincide con legacyCoachUid.');
  if (!account.exists || !tenant.exists) fail('El coach debe existir en el modelo multi-coach antes de migrar.');
}

async function lookupIdentity(legacyClientId: string): Promise<string | null> {
  const mapping = await legacyMapRef(legacyClientId).get();
  return mapping.exists && typeof mapping.data()?.personId === 'string' ? mapping.data()!.personId : null;
}

async function verifyAuthUser(uid: string) {
  try { return await auth.getUser(uid); }
  catch { return null; }
}

async function migrateClient(runId: string, coachUid: string, snap: DocumentSnapshot) {
  const clientId = snap.id;
  const client = snap.data() || {};
  const personId = personIdFor(clientId);
  const sourceHash = sourceFingerprint(snap);
  const solo = client.solo === true && client.self === clientId.slice(2) && clientId === `s_${client.self}`;
  const identityUid = solo ? normalizeSourceId(client.self) : null;
  const authUser = identityUid ? await verifyAuthUser(identityUid) : null;
  const effectiveCoachUid = solo ? null : coachUid;
  const profileSnapshot = await db.doc(`perfiles/${clientId}`).get();
  const profile = profileSnapshot.exists ? profileSnapshot.data() : undefined;
  const privateNoteSnapshot = await db.doc(`privnotes/${clientId}`).get();

  await upsertTarget(runId, `clients/${clientId}`, `people/${personId}`, {
    ...(effectiveCoachUid ? { activeCoachUid: effectiveCoachUid } : {}),
    identityState: solo ? (authUser ? 'legacy-independent-auth' : 'legacy-independent-unresolved') : 'legacy-linked',
    ...(client.createdAt !== undefined ? { createdAt: client.createdAt } : {}),
    legacyCreatedAt: client.createdAt ?? null
  }, sourceHash);
  await upsertTarget(runId, `clients/${clientId}`, `clientIdentities/${personId}`, identityFields(client, clientId), sourceHash);
  // Older coach builds stored private notes directly on clients/{id}; move that
  // fallback only when the dedicated privnotes document is absent.
  if (!privateNoteSnapshot.exists && client.notes !== undefined) {
    await upsertTarget(runId, `clients/${clientId}`, `coachTenants/${coachUid}/privateNotes/${personId}`,
      { notes: client.notes, migratedFromEmbeddedClient: true }, sourceHash);
  }

  const program = planFields(client);
  const destinationPlan = solo
    ? `people/${personId}/clientPlans/current`
    : `coachTenants/${coachUid}/clientPlans/${personId}`;
  if (Object.keys(program).length) {
    await upsertTarget(runId, `clients/${clientId}`, destinationPlan, program, sourceHash);
  }
  const questionnaire = profileFields(profile, client);
  if (Object.keys(questionnaire).length) {
    const profileSourceHash = profileSnapshot.exists ? sourceFingerprint(profileSnapshot) : sourceHash;
    await upsertTarget(runId, profileSnapshot.exists ? `perfiles/${clientId}` : `clients/${clientId}`, `trainingProfiles/${personId}`, questionnaire, profileSourceHash);
  }
  await upsertTarget(runId, `clients/${clientId}`, `legacyIdentityMap/${clientId}`, {
    personId, initialCoachUid: effectiveCoachUid, status: solo && !authUser ? 'needs-identity-review' : 'active',
    legacySourceHash: sourceHash
  }, sourceHash);
  if (!solo) {
    await upsertTarget(runId, `clients/${clientId}`, `coachTenants/${coachUid}/memberships/${personId}`, {
      personId, status: 'active', initialSource: 'legacy-single-coach',
      legacyClientIdHash: hash(clientId), activatedAt: client.createdAt ?? Timestamp.now()
    }, sourceHash);
  } else if (authUser && identityUid) {
    const existing = await identityMapRef(identityUid).get();
    if (existing.exists && existing.data()?.personId !== personId) fail(`identity_conflict:${hash(identityUid).slice(0, 16)}`);
    await upsertTarget(runId, `clients/${clientId}`, `authIdentityMap/${identityUid}`, {
      personId, status: 'active', provider: authUser.providerData.map(x => x.providerId).join(',') || 'legacy-auth',
      migrationEvidence: 'legacy-solo-self-and-auth-uid'
    }, sourceHash);
  } else if (solo) {
    await recordError(runId, 'clients', clientId, 'independent-auth-account-missing');
  }
}

async function migrateProfile(runId: string, snap: DocumentSnapshot) {
  const personId = await lookupIdentity(snap.id);
  if (!personId) return recordError(runId, 'profiles', snap.id, 'orphan-profile-no-legacy-identity');
  const client = await db.doc(`clients/${snap.id}`).get();
  const data = profileFields(snap.data() || {}, client.data() || {});
  await upsertTarget(runId, `perfiles/${snap.id}`, `trainingProfiles/${personId}`, data, sourceFingerprint(snap));
}

async function migrateLink(runId: string, snap: DocumentSnapshot) {
  const link = snap.data() || {};
  const clientId = normalizeSourceId(link.clientId);
  if (!clientId) return recordError(runId, 'links', snap.id, 'invalid-client-reference');
  const clientSnap = await db.doc(`clients/${clientId}`).get();
  if (!clientSnap.exists || clientSnap.data()?.solo === true || typeof clientSnap.data()?.code !== 'string'
    || link.code !== clientSnap.data()?.code) {
    return recordError(runId, 'links', snap.id, 'link-not-backed-by-current-auth-and-client-code');
  }
  const personId = await lookupIdentity(clientId);
  if (!personId) return recordError(runId, 'links', snap.id, 'link-has-no-migrated-person');
  const authUser = await verifyAuthUser(snap.id);
  if (!authUser) return recordError(runId, 'links', snap.id, 'linked-auth-account-not-found');
  const existing = await identityMapRef(snap.id).get();
  if (existing.exists && existing.data()?.personId !== personId) {
    return recordError(runId, 'links', snap.id, 'auth-uid-mapped-to-different-person');
  }
  await upsertTarget(runId, `links/${snap.id}`, `authIdentityMap/${snap.id}`, {
    personId, status: 'active', provider: authUser.providerData.map(x => x.providerId).join(',') || 'legacy-auth',
    migrationEvidence: 'legacy-link-doc-and-auth-account'
  }, sourceFingerprint(snap));
}

async function migrateRecord(runId: string, coachUid: string, phase: 'sessions' | 'logs' | 'live', snap: DocumentSnapshot) {
  const raw = snap.data() || {};
  const legacyClientId = normalizeSourceId(raw.clientId) || (phase === 'live' ? snap.id : null);
  if (!legacyClientId) return recordError(runId, phase, snap.id, 'missing-legacy-client-reference');
  const personId = await lookupIdentity(legacyClientId);
  if (!personId) return recordError(runId, phase, snap.id, 'orphan-record-no-legacy-identity');
  const targetId = phase === 'live' ? `legacy-live-${snap.id}` : snap.id;
  const collection = phase === 'logs' ? 'logs' : 'sessions';
  const path = `trainingRecords/${personId}/${collection}/${targetId}`;
  const { clientId: _legacyClientId, ...rest } = raw;
  const payload: DocumentData = {
    ...rest, personId,
    ...(phase === 'live' ? { lifecycle: 'in_progress', legacyLiveSnapshot: true } : {})
  };
  await upsertTarget(runId, `${phase}/${snap.id}`, path, payload, sourceFingerprint(snap));
}

async function migratePrivateNote(runId: string, coachUid: string, snap: DocumentSnapshot) {
  if (snap.id === '_anim3d') {
    return upsertTarget(runId, 'privnotes/_anim3d', `coachTenants/${coachUid}/settings/legacyAnimationNotes`, snap.data() || {}, sourceFingerprint(snap));
  }
  const personId = await lookupIdentity(snap.id);
  if (!personId) return recordError(runId, 'privateNotes', snap.id, 'orphan-private-note-no-legacy-identity');
  await upsertTarget(runId, `privnotes/${snap.id}`, `coachTenants/${coachUid}/privateNotes/${personId}`, snap.data() || {}, sourceFingerprint(snap));
}

async function migrateSharedCoachRecord(runId: string, coachUid: string, phase: 'library' | 'templates' | 'media', snap: DocumentSnapshot) {
  const subcollection = phase;
  const path = `coachTenants/${coachUid}/${subcollection}/${snap.id}`;
  await upsertTarget(runId, `${phase}/${snap.id}`, path, snap.data() || {}, sourceFingerprint(snap));
}

async function migrateCoachProfile(runId: string, coachUid: string) {
  const snap = await db.doc('meta/profile').get();
  if (!snap.exists) return;
  await upsertTarget(runId, 'meta/profile', `coachTenants/${coachUid}/settings/legacyProfile`, snap.data() || {}, sourceFingerprint(snap));
}

async function handleDocument(runId: string, coachUid: string, phase: Phase, snap: DocumentSnapshot) {
  switch (phase) {
    case 'clients': return migrateClient(runId, coachUid, snap);
    case 'profiles': return migrateProfile(runId, snap);
    case 'links': return migrateLink(runId, snap);
    case 'sessions': case 'logs': case 'live': return migrateRecord(runId, coachUid, phase, snap);
    case 'privateNotes': return migratePrivateNote(runId, coachUid, snap);
    case 'library': case 'templates': case 'media': return migrateSharedCoachRecord(runId, coachUid, phase, snap);
    case 'coachProfile': return migrateCoachProfile(runId, coachUid);
  }
}

async function persistFlagsIfMissing(): Promise<void> {
  await db.runTransaction(async tx => {
    const ref = db.doc(MIGRATION_FLAGS_PATH);
    const existing = await tx.get(ref);
    if (!existing.exists) tx.create(ref, {
      schemaVersion: MIGRATION_SCHEMA_VERSION,
      stage: 'legacy-read',
      flags: { legacyRead: true, multiCoachRead: false, dualWrite: false, cutover: false },
      updatedAt: FieldValue.serverTimestamp()
    });
  });
}

function phaseCollection(phase: Phase) {
  return collectionFor(phase);
}

async function pageFor(phase: Phase, cursor: string | null, pageSize: number) {
  if (phase === 'coachProfile') return null;
  let query = phaseCollection(phase)!.orderBy(FieldPath.documentId()).limit(pageSize);
  if (cursor) query = query.startAfter(cursor);
  return query.get();
}

export async function previewLegacyMigration(options: { legacyCoachUid?: string; pageSize?: number }) {
  assertDemoMigrationEnvironment();
  const configuredCoach = options.legacyCoachUid || (await db.doc('meta/trainer').get()).data()?.uid;
  if (typeof configuredCoach !== 'string' || !/^[A-Za-z0-9_-]{1,128}$/.test(configuredCoach)) fail('No hay un UID de entrenador legacy válido en meta/trainer.');
  const pageSize = options.pageSize ?? DEFAULT_PAGE_SIZE;
  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > MAX_PAGE_SIZE) fail(`pageSize debe estar entre 1 y ${MAX_PAGE_SIZE}.`);
  await ensureLegacyCoach(configuredCoach);
  const counts: Record<string, number> = {};
  let legacyClients = 0;
  for (const phase of PHASES) {
    if (phase === 'coachProfile') {
      counts[phase] = (await db.doc('meta/profile').get()).exists ? 1 : 0;
      continue;
    }
    let cursor: string | null = null;
    let count = 0;
    while (true) {
      const page = await pageFor(phase, cursor, pageSize);
      if (!page || page.empty) break;
      count += page.size;
      cursor = page.docs.at(-1)!.id;
    }
    counts[phase] = count;
    if (phase === 'clients') legacyClients = count;
  }
  const skipped = {
    codes: (await db.collection('codes').count().get()).data().count,
    pushDevices: (await db.collectionGroup('devices').count().get()).data().count,
    waitlist: (await db.collection('waitlist').count().get()).data().count
  };
  return {
    mode: 'dry-run' as const, writes: 0, legacyCoachUid: configuredCoach,
    schemaVersion: MIGRATION_SCHEMA_VERSION, counts, skipped,
    warnings: [
      `${legacyClients} documentos clients serán clasificados por identidad y solo migrados a la membresía del coach indicado si el entrenador legacy coincide.`,
      'Las colecciones codes, push y waitlist se conservan en legacy y no se copian: contienen credenciales de enlace, tokens de dispositivo o solicitudes no convertidas en clientes.',
      'El contenido local de localStorage y sesiones vivas que solo existan en dispositivos no es visible al backend; requiere sincronización de una versión compatible.'
    ]
  };
}

async function initializeRun(options: Required<MigrationOptions>) {
  await ensureLegacyCoach(options.legacyCoachUid);
  await persistFlagsIfMissing();
  const ref = runRef(options.runId);
  await db.runTransaction(async tx => {
    const existing = await tx.get(ref);
    if (!existing.exists) {
      tx.create(ref, {
        runId: options.runId, legacyCoachUid: options.legacyCoachUid,
        schemaVersion: MIGRATION_SCHEMA_VERSION, status: 'running', phaseIndex: 0,
        cursors: {}, pagesCompleted: 0, documentsSeen: 0, errorsCount: 0,
        createdAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp()
      });
      return;
    }
    const run = existing.data()!;
    if (run.legacyCoachUid !== options.legacyCoachUid || run.schemaVersion !== MIGRATION_SCHEMA_VERSION) {
      fail('runId ya existe con otro coach o versión de esquema.');
    }
    if (run.status === 'completed') return;
    if (run.status === 'completed-with-errors') {
      tx.update(ref, { status: 'running', phaseIndex: 0, cursors: {}, pagesCompleted: 0, errorsCount: 0, resumedAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp() });
    } else if (run.status === 'paused') {
      tx.update(ref, { status: 'running', resumedAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp() });
    }
  });
}

async function reconcileMigratedMembershipCount(runId: string, coachUid: string): Promise<number> {
  const tenantRef = db.doc(`coachTenants/${coachUid}`);
  const subscriptionRef = db.doc(`subscriptions/${coachUid}`);
  const result = await db.runTransaction(async tx => {
    const [tenant, subscription, memberships] = await Promise.all([
      tx.get(tenantRef), tx.get(subscriptionRef),
      tx.get(db.collection(`coachTenants/${coachUid}/memberships`).where('status', '==', 'active'))
    ]);
    if (!tenant.exists) fail('El tenant desapareció durante la migración.');
    const activeClientCount = memberships.size;
    tx.set(tenantRef, { activeClientCount, migrationCountReconciledAt: FieldValue.serverTimestamp() }, { merge: true });
    if (subscription.exists) {
      tx.update(subscriptionRef, { activeClientCount, migrationCountReconciledAt: FieldValue.serverTimestamp() });
      const limit = subscription.data()?.activeClientLimit;
      return { activeClientCount, limitExceeded: Number.isSafeInteger(limit) && activeClientCount > limit };
    }
    return { activeClientCount, limitExceeded: false };
  });
  if (result.limitExceeded) await recordError(runId, 'membershipCount', coachUid, 'legacy-memberships-exceed-current-plan-limit');
  else await clearError(runId, 'membershipCount', coachUid);
  return result.activeClientCount;
}

export async function executeLegacyMigration(input: MigrationOptions) {
  const options = validOptions(input);
  await initializeRun(options);
  const ref = runRef(options.runId);
  const initial = (await ref.get()).data()!;
  if (initial.status === 'completed') return { runId: options.runId, status: 'completed', alreadyCompleted: true };
  let pagesThisCall = 0;
  while (true) {
    const current = (await ref.get()).data()!;
    if (current.phaseIndex >= PHASES.length) break;
    const phase = PHASES[current.phaseIndex] as Phase;
    if (phase === 'coachProfile') {
      try { await migrateCoachProfile(options.runId, options.legacyCoachUid); }
      catch (error) { await recordError(options.runId, phase, 'meta/profile', safeErrorCode(error)); }
      await ref.update({ phaseIndex: current.phaseIndex + 1, updatedAt: FieldValue.serverTimestamp() });
      continue;
    }
    const cursor = (current.cursors || {})[phase] || null;
    const page = await pageFor(phase, cursor, options.pageSize);
    if (!page || page.empty) {
      await ref.update({ phaseIndex: current.phaseIndex + 1, updatedAt: FieldValue.serverTimestamp() });
      continue;
    }
    for (const snap of page.docs) {
      // Clear a previous attempt before processing. A validation branch inside
      // handleDocument may intentionally record a durable error for this run.
      await clearError(options.runId, phase, snap.id);
      try {
        await handleDocument(options.runId, options.legacyCoachUid, phase, snap);
      } catch (error) {
        await recordError(options.runId, phase, snap.id, safeErrorCode(error));
      }
    }
    const errors = await errorCollection(options.runId).get();
    await ref.update({
      [`cursors.${phase}`]: page.docs.at(-1)!.id,
      pagesCompleted: FieldValue.increment(1), documentsSeen: FieldValue.increment(page.size),
      errorsCount: errors.size, updatedAt: FieldValue.serverTimestamp()
    });
    pagesThisCall++;
    if (pagesThisCall >= options.maxPages) {
      await ref.update({ status: 'paused', updatedAt: FieldValue.serverTimestamp() });
      return { runId: options.runId, status: 'paused', phase, pagesThisCall, nextCursor: page.docs.at(-1)!.id, errors: errors.size };
    }
  }
  const activeMembershipCount = await reconcileMigratedMembershipCount(options.runId, options.legacyCoachUid);
  const errors = await errorCollection(options.runId).get();
  const status = errors.empty ? 'completed' : 'completed-with-errors';
  await ref.update({ status, phaseIndex: PHASES.length, errorsCount: errors.size, activeMembershipCount, completedAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp() });
  return { runId: options.runId, status, pagesThisCall, errors: errors.size, activeMembershipCount };
}

function safeErrorCode(error: unknown): string {
  const message = error instanceof Error ? error.message : 'migration-error';
  if (message.startsWith('target_conflict:')) return 'target-conflict';
  if (message.startsWith('identity_conflict:')) return 'identity-conflict';
  if (message.startsWith('Checkpoint inconsistente')) return 'checkpoint-inconsistent';
  return message.split(':')[0].replace(/[^a-z0-9_-]/gi, '-').slice(0, 80) || 'migration-error';
}

export async function rollbackLegacyMigration(runIdInput: string, pageSize = DEFAULT_PAGE_SIZE) {
  assertDemoMigrationEnvironment();
  if (!/^[A-Za-z0-9_-]{1,64}$/.test(runIdInput)) fail('runId inválido.');
  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > MAX_PAGE_SIZE) fail(`pageSize debe estar entre 1 y ${MAX_PAGE_SIZE}.`);
  const run = await runRef(runIdInput).get();
  if (!run.exists) fail('No existe el punto de recuperación solicitado.');
  const manifestCollection = targetManifestCollection(runIdInput);
  let cursor: string | null = null;
  let deleted = 0;
  let preserved = 0;
  let conflicts = 0;
  while (true) {
    let query = manifestCollection.orderBy(FieldPath.documentId()).limit(pageSize);
    if (cursor) query = query.startAfter(cursor);
    const page = await query.get();
    if (page.empty) break;
    for (const item of page.docs) {
      const manifest = item.data();
      if (manifest.createdByRun !== true || manifest.status === 'rolled-back') { preserved++; continue; }
      const path = manifest.targetPath;
      if (typeof path !== 'string' || path.split('/').length % 2 !== 0 || path.startsWith('migrationRuns/')) {
        conflicts++;
        await recordError(runIdInput, 'rollback', item.id, 'invalid-target-path');
        continue;
      }
      const targetRef = db.doc(path);
      const result = await db.runTransaction(async tx => {
        const [target, currentManifest] = await Promise.all([tx.get(targetRef), tx.get(item.ref)]);
        if (!target.exists) {
          tx.update(item.ref, { status: 'rolled-back', rolledBackAt: FieldValue.serverTimestamp() });
          return 'absent' as const;
        }
        const data = target.data()!;
        const unchanged = data.migrationRunId === runIdInput
          && digest(removeMigrationMetadata(data)) === currentManifest.data()?.targetFingerprint;
        if (!unchanged) {
          tx.update(item.ref, { status: 'rollback-conflict', rollbackCheckedAt: FieldValue.serverTimestamp() });
          return 'conflict' as const;
        }
        tx.delete(targetRef);
        tx.update(item.ref, { status: 'rolled-back', rolledBackAt: FieldValue.serverTimestamp() });
        return 'deleted' as const;
      });
      if (result === 'deleted' || result === 'absent') deleted++;
      else {
        conflicts++;
        await recordError(runIdInput, 'rollback', item.id, 'target-modified-after-migration');
      }
    }
    cursor = page.docs.at(-1)!.id;
  }
  const activeMembershipCount = await reconcileMigratedMembershipCount(runIdInput, run.data()!.legacyCoachUid);
  const status = conflicts ? 'rollback-partial' : 'rolled-back';
  await runRef(runIdInput).update({ rollbackStatus: status, rollbackDeleted: deleted, rollbackPreserved: preserved, rollbackConflicts: conflicts, rollbackActiveMembershipCount: activeMembershipCount, rolledBackAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp() });
  return { runId: runIdInput, status, deleted, preserved, conflicts, activeMembershipCount };
}

export async function reconcileLegacyMigration(runIdInput: string, pageSize = DEFAULT_PAGE_SIZE) {
  assertDemoMigrationEnvironment();
  if (!/^[A-Za-z0-9_-]{1,64}$/.test(runIdInput)) fail('runId inválido.');
  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > MAX_PAGE_SIZE) fail(`pageSize debe estar entre 1 y ${MAX_PAGE_SIZE}.`);
  const runSnap = await runRef(runIdInput).get();
  if (!runSnap.exists) fail('No existe el punto de recuperación solicitado.');
  const run = runSnap.data()!;
  const mismatches: string[] = [];
  let cursor: string | null = null;
  let scanned = 0;
  while (true) {
    let query = targetManifestCollection(runIdInput).orderBy(FieldPath.documentId()).limit(pageSize);
    if (cursor) query = query.startAfter(cursor);
    const page = await query.get();
    if (page.empty) break;
    for (const item of page.docs) {
      const entry = item.data();
      if (entry.status === 'rolled-back' || typeof entry.targetPath !== 'string') continue;
      const target = await db.doc(entry.targetPath).get();
      if (!target.exists || digest(removeMigrationMetadata(target.data()!)) !== entry.targetFingerprint) mismatches.push(item.id);
      scanned++;
    }
    cursor = page.docs.at(-1)!.id;
  }
  const errors = await errorCollection(runIdInput).get();
  const result = { runId: runIdInput, scanned, mismatchCount: mismatches.length, errorCount: errors.size, schemaVersion: run.schemaVersion };
  await runRef(runIdInput).update({ reconciliation: result, reconciledAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp() });
  return result;
}

export async function listMigrationErrors(runIdInput: string, pageSize = DEFAULT_PAGE_SIZE) {
  assertDemoMigrationEnvironment();
  const page = await errorCollection(runIdInput).orderBy(FieldPath.documentId()).limit(pageSize).get();
  return page.docs.map(doc => ({ id: doc.id, ...doc.data() }));
}
