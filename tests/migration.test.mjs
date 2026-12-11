import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { initializeTestEnvironment } from '@firebase/rules-unit-testing';
import { auth, db, Timestamp } from '../functions/lib/src/firebase.js';
import {
  assertDemoMigrationEnvironment, executeLegacyMigration, listMigrationErrors,
  previewLegacyMigration, reconcileLegacyMigration, rollbackLegacyMigration
} from '../functions/lib/src/migration-service.js';

let rulesEnv;
const coach = 'legacy-coach-synthetic';
const uid = 'legacy-auth-synthetic';
const anonymousUid = 'legacy-anonymous-auth-synthetic';
const run = 'migration-resume-test';
const personId = `p_${createHash('sha256').update('reps-legacy-person-v1:legacy-client-synthetic').digest('hex').slice(0, 32)}`;

before(async () => {
  assert.equal(process.env.GCLOUD_PROJECT, 'demo-reps');
  assert.ok(process.env.FIRESTORE_EMULATOR_HOST);
  assert.ok(process.env.FIREBASE_AUTH_EMULATOR_HOST);
  rulesEnv = await initializeTestEnvironment({ projectId: 'demo-reps', firestore: { rules: readFileSync('public/firestore.rules', 'utf8') } });
  try { await auth.getUser(uid); }
  catch { await auth.createUser({ uid, email: 'legacy.synthetic@example.test', emailVerified: true }); }
  try { await auth.getUser(anonymousUid); }
  catch { await auth.createUser({ uid: anonymousUid }); }
});
after(async () => { await rulesEnv?.cleanup(); });

async function seed() {
  await rulesEnv.clearFirestore();
  await db.doc('meta/trainer').set({ uid: coach });
  await db.doc(`coachAccounts/${coach}`).set({ accountStatus: 'active' });
  await db.doc(`coachTenants/${coach}`).set({ ownerUid: coach, activeClientCount: 0 });
  await db.doc(`subscriptions/${coach}`).set({ status: 'trialing', activeClientLimit: 5, activeClientCount: 0 });
  const created = Timestamp.fromMillis(1700000000000);
  await db.doc('clients/legacy-client-synthetic').set({
    name: 'Cliente Sintético', code: 'code-synthetic-42', createdAt: created,
    quiz: { goal: 'fuerza-sintetica' }, perfil: { injuries: ['hombro-sintetico'] },
    routine: [{ day: 'A', exercises: [{ id: 'squat-synthetic', sets: 3, reps: 8, weight: 42.5 }] }],
    progMode: 'double-progression', progDec: { 'squat-synthetic': { next: 45, unit: 'kg' } }
  });
  await db.doc('clients/legacy-anonymous-client-synthetic').set({
    name: 'Cliente anónimo sintético', note: 'Nota visible sintética', notes: { notes: 'Nota privada de fallback sintética' }, code: 'anonymous-code-synthetic'
  });
  await db.doc('links/legacy-anonymous-auth-synthetic').set({ clientId: 'legacy-anonymous-client-synthetic', code: 'anonymous-code-synthetic' });
  await db.doc('clients/s_unresolved-synthetic').set({ self: 'unresolved-synthetic', solo: true, name: 'Independiente sin Auth' });
  await db.doc('perfiles/legacy-client-synthetic').set({ injuries: ['hombro-sintetico'], preferences: { unit: 'kg' } });
  await db.doc(`links/${uid}`).set({ clientId: 'legacy-client-synthetic', code: 'code-synthetic-42' });
  await db.doc('sessions/session-preserve-synthetic').set({ clientId: 'legacy-client-synthetic', date: created, exercises: [{ name: 'Sentadilla sintética', sets: [{ reps: 8, w: 42.5, unit: 'kg' }] }] });
  await db.doc('logs/log-preserve-synthetic').set({ clientId: 'legacy-client-synthetic', sessionId: 'session-preserve-synthetic', reps: 8, weight: 42.5, date: created });
  await db.doc('sessions/session-orphan-synthetic').set({ clientId: 'missing-client-synthetic', date: created });
  await db.doc('live/legacy-client-synthetic').set({ clientId: 'legacy-client-synthetic', startedAt: created, exercises: [{ id: 'squat-synthetic', completedSets: [{ reps: 8, weight: 42.5 }] }] });
  await db.doc('privnotes/legacy-client-synthetic').set({ note: 'nota privada sintética' });
  await db.doc('privnotes/_anim3d').set({ squat: 'synthetic-animation' });
  await db.doc('library/squat-synthetic').set({ name: 'Sentadilla sintética', sets: 3, reps: 8, rest: 90, substitutions: ['box-squat-synthetic'] });
  await db.doc('templates/template-synthetic').set({ routine: [{ exerciseId: 'squat-synthetic' }] });
  await db.doc('media/media-synthetic').set({ storagePath: 'synthetic/squat.webp' });
  await db.doc('codes/code-synthetic-42').set({ clientId: 'legacy-client-synthetic' });
  await db.doc('push/client-synthetic/devices/device-synthetic').set({ token: 'synthetic-token' });
  await db.doc('waitlist/waiter-synthetic').set({ displayName: 'Synthetic coach' });
}

test('demo-reps guard rejects any non-emulator or non-demo project configuration', () => {
  const oldProject = process.env.GCLOUD_PROJECT;
  process.env.GCLOUD_PROJECT = 'not-demo-reps';
  assert.throws(assertDemoMigrationEnvironment, /demo-reps/);
  process.env.GCLOUD_PROJECT = oldProject;
  assert.doesNotThrow(assertDemoMigrationEnvironment);
});

test('dry-run is read-only and reports legacy records without copying credentials or push tokens', async () => {
  await seed();
  const result = await previewLegacyMigration({ pageSize: 2 });
  assert.equal(result.mode, 'dry-run');
  assert.equal(result.writes, 0);
  assert.equal((await db.doc(`people/${personId}`).get()).exists, false);
  assert.equal((await db.doc('migrationControl/multicoach').get()).exists, false);
  assert.equal(result.skipped.codes, 1);
  assert.equal(result.skipped.pushDevices, 1);
});

test('paginates, pauses and resumes while preserving history, plan, profile, identity and tenant references', async () => {
  await seed();
  const first = await executeLegacyMigration({ legacyCoachUid: coach, runId: run, pageSize: 1, maxPages: 1 });
  assert.equal(first.status, 'paused');
  const resumed = await executeLegacyMigration({ legacyCoachUid: coach, runId: run, pageSize: 1 });
  assert.equal(resumed.status, 'completed-with-errors');
  assert.equal(resumed.activeMembershipCount, 2);
  assert.equal((await db.doc(`coachTenants/${coach}`).get()).data().activeClientCount, 2);
  assert.equal((await db.doc(`subscriptions/${coach}`).get()).data().activeClientCount, 2);

  const plan = (await db.doc(`coachTenants/${coach}/clientPlans/${personId}`).get()).data();
  assert.equal(plan.routine[0].exercises[0].weight, 42.5);
  assert.equal(plan.progMode, 'double-progression');
  assert.equal(plan.progDec['squat-synthetic'].next, 45);
  const profile = (await db.doc(`trainingProfiles/${personId}`).get()).data();
  assert.deepEqual(profile.injuries, ['hombro-sintetico']);
  assert.deepEqual(profile.preferences, { unit: 'kg' });
  const person = (await db.doc(`people/${personId}`).get()).data();
  assert.equal(person.activeCoachUid, coach);
  assert.equal((await db.doc(`authIdentityMap/${uid}`).get()).data().personId, personId);
  const anonymousPersonId = `p_${createHash('sha256').update('reps-legacy-person-v1:legacy-anonymous-client-synthetic').digest('hex').slice(0, 32)}`;
  assert.equal((await db.doc(`authIdentityMap/${anonymousUid}`).get()).data().personId, anonymousPersonId);
  assert.equal((await db.doc(`clientIdentities/${anonymousPersonId}`).get()).data().note, 'Nota visible sintética');
  assert.equal((await db.doc(`coachTenants/${coach}/privateNotes/${anonymousPersonId}`).get()).data().notes.notes, 'Nota privada de fallback sintética');
  const unresolvedPersonId = `p_${createHash('sha256').update('reps-legacy-person-v1:s_unresolved-synthetic').digest('hex').slice(0, 32)}`;
  assert.equal((await db.doc(`people/${unresolvedPersonId}`).get()).data().identityState, 'legacy-independent-unresolved');
  assert.equal((await db.doc(`authIdentityMap/unresolved-synthetic`).get()).exists, false);
  assert.equal((await db.doc(`coachTenants/${coach}/memberships/${personId}`).get()).exists, true);

  const session = (await db.doc(`trainingRecords/${personId}/sessions/session-preserve-synthetic`).get()).data();
  assert.equal(session.date.toMillis(), 1700000000000);
  assert.equal(session.exercises[0].sets[0].w, 42.5);
  assert.equal(session.personId, personId);
  assert.equal((await db.doc(`trainingRecords/${personId}/logs/log-preserve-synthetic`).get()).exists, true);
  assert.equal((await db.doc(`trainingRecords/${personId}/sessions/legacy-live-legacy-client-synthetic`).get()).data().lifecycle, 'in_progress');
  assert.equal((await db.doc(`coachTenants/${coach}/privateNotes/${personId}`).get()).exists, true);
  assert.equal((await db.doc(`coachTenants/${coach}/library/squat-synthetic`).get()).exists, true);
  assert.equal((await db.doc(`coachTenants/${coach}/templates/template-synthetic`).get()).exists, true);
  assert.equal((await db.doc(`coachTenants/${coach}/media/media-synthetic`).get()).exists, true);
  assert.equal((await db.doc(`coachTenants/${coach}/settings/legacyAnimationNotes`).get()).exists, true);
  assert.equal((await db.doc('trainingRecords/unknown/sessions/session-orphan-synthetic').get()).exists, false);
  const errors = await listMigrationErrors(run);
  assert.ok(errors.some(error => error.code === 'orphan-record-no-legacy-identity'));
  assert.ok(errors.some(error => error.code === 'independent-auth-account-missing'));
  assert.ok(errors.every(error => !JSON.stringify(error).includes('session-orphan-synthetic')));
  assert.equal((await db.doc('codes/code-synthetic-42').get()).exists, true);
  assert.equal((await db.doc('push/client-synthetic/devices/device-synthetic').get()).exists, true);
  assert.equal((await db.doc('waitlist/waiter-synthetic').get()).exists, true);
  assert.equal((await db.doc('clients/legacy-client-synthetic').get()).exists, true);
  assert.equal((await db.doc('migrationControl/multicoach').get()).data().flags.cutover, false);
  assert.equal((await reconcileLegacyMigration(run)).mismatchCount, 0);
});

test('same run is idempotent and completed run does not duplicate target records', async () => {
  const before = await db.collection(`trainingRecords/${personId}/sessions`).get();
  assert.equal(before.size, 2);
  const result = await executeLegacyMigration({ legacyCoachUid: coach, runId: run });
  assert.equal(result.status, 'completed-with-errors');
  assert.equal((await db.collection(`trainingRecords/${personId}/sessions`).get()).size, 2);
});

test('rollback removes only unchanged targets created by the run and leaves originals intact', async () => {
  await db.doc(`trainingProfiles/${personId}`).update({ addedAfterMigration: true });
  const result = await rollbackLegacyMigration(run, 2);
  assert.equal(result.status, 'rollback-partial');
  assert.equal(result.conflicts, 1);
  assert.equal((await db.doc('clients/legacy-client-synthetic').get()).exists, true);
  assert.equal((await db.doc('sessions/session-preserve-synthetic').get()).exists, true);
  assert.equal((await db.doc(`people/${personId}`).get()).exists, false);
  assert.equal((await db.doc(`trainingProfiles/${personId}`).get()).data().addedAfterMigration, true);
  assert.equal(result.activeMembershipCount, 0);
  assert.equal((await db.doc(`coachTenants/${coach}`).get()).data().activeClientCount, 0);
  assert.equal((await db.doc(`subscriptions/${coach}`).get()).data().activeClientCount, 0);
});

test('incorrect legacy link code never creates an auth identity mapping', async () => {
  await seed();
  await db.doc(`links/${uid}`).set({ clientId: 'legacy-client-synthetic', code: 'incorrect-synthetic-code' });
  const result = await executeLegacyMigration({ legacyCoachUid: coach, runId: 'migration-bad-link', pageSize: 100 });
  assert.equal(result.status, 'completed-with-errors');
  assert.equal((await db.doc(`authIdentityMap/${uid}`).get()).exists, false);
  assert.ok((await listMigrationErrors('migration-bad-link')).some(error => error.code === 'link-not-backed-by-current-auth-and-client-code'));
});
