import { before, after, test } from 'node:test';
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { initializeTestEnvironment, assertFails } from '@firebase/rules-unit-testing';
import { doc, getDoc, setDoc } from 'firebase/firestore';
import { app, auth as adminAuth, db as adminDb, Timestamp } from '../functions/lib/src/firebase.js';
import {
  acceptCoachInvitation, activateCoach, bootstrapInitialAdmin, inviteCoach,
  listActiveClientCounts, listCoaches, reactivateCoach, revokeAdministrator,
  suspendCoach, updateCommercialState
} from '../functions/lib/src/admin-service.js';

const projectId = 'demo-reps';
let rulesEnv;
const users = {
  admin: { uid: 'admin-primary', email: 'admin.primary@example.test' },
  admin2: { uid: 'admin-secondary', email: 'admin.secondary@example.test' },
  external: { uid: 'external-user', email: 'external@example.test' },
  unverified: { uid: 'unverified-user', email: 'unverified@example.test' },
  coach: { uid: 'coach-invitee', email: 'coach.invited@example.test' },
  wrongEmail: { uid: 'coach-wrong-email', email: 'different@example.test' },
  replay: { uid: 'coach-replay', email: 'another@example.test' }
};
const localPassword = randomBytes(24).toString('base64url');

async function ensureUser({ uid, email }, emailVerified = true) {
  try { await adminAuth.getUser(uid); await adminAuth.updateUser(uid, { email, emailVerified, disabled: false }); }
  catch { await adminAuth.createUser({ uid, email, emailVerified, password: localPassword }); }
}

async function reset({ activeAdmins = [users.admin], includeCoach = true } = {}) {
  await rulesEnv.clearFirestore();
  for (const user of activeAdmins) {
    await adminDb.doc(`platformAdmins/${user.uid}`).set({ active: true, email: user.email, emailNormalized: user.email.toLowerCase() });
  }
  if (includeCoach) {
    await adminDb.doc('coachAccounts/coach-existing').set({
      accountStatus: 'active', email: 'coach.existing@example.test', emailNormalized: 'coach.existing@example.test',
      createdAt: Timestamp.now(), invitationAcceptedAt: Timestamp.now()
    });
    await adminDb.doc('coachTenants/coach-existing').set({ ownerUid: 'coach-existing' });
    await adminDb.doc('subscriptions/coach-existing').set({ status: 'trialing', planKey: 'trial', activeClientLimit: 5 });
    await adminDb.doc('coachTenants/coach-existing/memberships/synthetic-person-1').set({ status: 'active', personId: 'synthetic-person-1' });
    await adminDb.doc('trainingRecords/synthetic-person-1/sessions/synthetic-session-1').set({ sessionId: 'synthetic-session-1', note: 'synthetic sports data' });
  }
}

function call(user, data = {}, overrides = {}) {
  return {
    auth: {
      uid: user.uid,
      token: { email: user.email, email_verified: true, ...overrides }
    },
    data
  };
}

function requestId(value) { return `req-${value}-0001`; }

async function expectCode(promise, code) {
  await assert.rejects(promise, error => error?.code === code);
}

async function emulatorIdToken(user) {
  const response = await fetch(`http://${process.env.FIREBASE_AUTH_EMULATOR_HOST}/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=demo-api-key`, {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ email: user.email, password: localPassword, returnSecureToken: true })
  });
  const payload = await response.json();
  assert.equal(response.ok, true, JSON.stringify(payload));
  return payload.idToken;
}

async function callFunctions(name, idToken, data) {
  const response = await fetch(`http://127.0.0.1:5001/${projectId}/us-central1/${name}`, {
    method: 'POST', headers: { authorization: `Bearer ${idToken}`, 'content-type': 'application/json' },
    body: JSON.stringify({ data })
  });
  return { status: response.status, body: await response.json() };
}

before(async () => {
  assert.equal(process.env.GCLOUD_PROJECT, projectId, 'tests must run under demo-reps');
  assert.ok(process.env.FIRESTORE_EMULATOR_HOST, 'Firestore Emulator must be active');
  assert.ok(process.env.FIREBASE_AUTH_EMULATOR_HOST, 'Auth Emulator must be active');
  rulesEnv = await initializeTestEnvironment({ projectId, firestore: { rules: (await import('node:fs')).readFileSync('public/firestore.rules', 'utf8') } });
  for (const user of Object.values(users)) await ensureUser(user, user.uid !== users.unverified.uid);
});
after(async () => {
  if (rulesEnv) await rulesEnv.cleanup();
  await app.delete();
});

test('initial administrator bootstrap is local-only, verified and one-time', async () => {
  await reset({ activeAdmins: [], includeCoach: false });
  const provisioned = await bootstrapInitialAdmin(users.admin.uid);
  assert.equal(provisioned.active, true);
  assert.equal(provisioned.alreadyProvisioned, false);
  assert.equal((await bootstrapInitialAdmin(users.admin.uid)).alreadyProvisioned, true);
  await expectCode(bootstrapInitialAdmin(users.external.uid), 'already-exists');
  await assertFails(setDoc(doc(rulesEnv.authenticatedContext(users.external.uid).firestore(), `platformAdmins/${users.external.uid}`), { active: true }));
});

test('authorized administrator may invite coaches and invitation creation is idempotent', async () => {
  await reset();
  const input = { email: users.coach.email, requestId: requestId('invite-idem') };
  const first = await inviteCoach(call(users.admin, input));
  const replay = await inviteCoach(call(users.admin, input));
  assert.equal(first.invitationId, replay.invitationId);
  assert.equal(typeof first.invitationToken, 'string');
  assert.equal(replay.invitationToken, null);
  assert.equal((await adminDb.doc(`invitations/${first.invitationId}`).get()).data().status, 'pending');
});

test('revoked administrator is denied using the same previously issued token claims', async () => {
  await reset({ activeAdmins: [users.admin, users.admin2] });
  await revokeAdministrator(call(users.admin, { adminUid: users.admin2.uid, requestId: requestId('revoke-admin') }));
  const oldToken = call(users.admin2, { requestId: requestId('stale-admin-token') }, { role: 'admin', email_verified: true });
  await expectCode(listCoaches(oldToken), 'permission-denied');
  assert.equal((await adminDb.doc(`platformAdmins/${users.admin2.uid}`).get()).data().active, false);
  await assert.ok((await adminAuth.getUser(users.admin2.uid)).tokensValidAfterTime);
});

test('Functions Emulator validates Auth Emulator tokens and revocation blocks an old admin ID token', async () => {
  await reset({ activeAdmins: [users.admin, users.admin2] });
  const adminToken = await emulatorIdToken(users.admin);
  const targetToken = await emulatorIdToken(users.admin2);
  const listed = await callFunctions('adminListCoaches', adminToken, { requestId: requestId('wire-list-admin') });
  assert.equal(listed.status, 200);
  assert.ok(Array.isArray(listed.body.result.coaches));
  const revoked = await callFunctions('adminRevokeAdministrator', adminToken, {
    adminUid: users.admin2.uid, requestId: requestId('wire-revoke-admin')
  });
  assert.equal(revoked.status, 200);
  const staleTokenAttempt = await callFunctions('adminListCoaches', targetToken, { requestId: requestId('wire-stale-token') });
  assert.equal(staleTokenAttempt.body.error.status, 'PERMISSION_DENIED');
  const externalToken = await emulatorIdToken(users.external);
  const externalAttempt = await callFunctions('adminListCoaches', externalToken, { requestId: requestId('wire-external') });
  assert.equal(externalAttempt.body.error.status, 'PERMISSION_DENIED');
});

test('external and unverified users cannot call administrative operations', async () => {
  await reset();
  await expectCode(listCoaches(call(users.external, { requestId: requestId('external-list') })), 'permission-denied');
  await expectCode(inviteCoach(call(users.external, { email: users.coach.email, requestId: requestId('external-invite') })), 'permission-denied');
  await expectCode(listCoaches(call(users.unverified, { requestId: requestId('unverified-list') })), 'permission-denied');
  await expectCode(listCoaches({ auth: null, data: { requestId: requestId('anonymous-list') } }), 'unauthenticated');
});

test('invite acceptance requires the invited verified email and creates only a pending coach account', async () => {
  await reset();
  const invitation = await inviteCoach(call(users.admin, { email: users.coach.email, requestId: requestId('accept-invite') }));
  await expectCode(acceptCoachInvitation(call(users.wrongEmail, { invitationToken: invitation.invitationToken })), 'permission-denied');
  const accepted = await acceptCoachInvitation(call(users.coach, { invitationToken: invitation.invitationToken }));
  assert.equal(accepted.accountStatus, 'pending');
  assert.equal((await adminDb.doc(`coachAccounts/${users.coach.uid}`).get()).data().accountStatus, 'pending');
  assert.equal((await adminDb.doc(`subscriptions/${users.coach.uid}`).get()).exists, false, 'trial starts only on activation');
});

test('expired invitations are denied', async () => {
  await reset();
  const invitation = await inviteCoach(call(users.admin, { email: users.coach.email, requestId: requestId('expire-invite') }));
  await adminDb.doc(`invitations/${invitation.invitationId}`).update({ expiresAt: Timestamp.fromMillis(Date.now() - 1000) });
  await expectCode(acceptCoachInvitation(call(users.coach, { invitationToken: invitation.invitationToken })), 'deadline-exceeded');
});

test('accepted invitation cannot be reused by another identity; same-identity retry is safe', async () => {
  await reset();
  const invitation = await inviteCoach(call(users.admin, { email: users.coach.email, requestId: requestId('reuse-invite') }));
  const first = await acceptCoachInvitation(call(users.coach, { invitationToken: invitation.invitationToken }));
  const sameIdentityReplay = await acceptCoachInvitation(call(users.coach, { invitationToken: invitation.invitationToken }));
  assert.equal(first.accountStatus, 'pending');
  assert.equal(sameIdentityReplay.replayed, true);
  await expectCode(acceptCoachInvitation(call(users.replay, { invitationToken: invitation.invitationToken })), 'permission-denied');
});

test('activation starts one 30-day trial and duplicate activation does not reset it', async () => {
  await reset();
  const invitation = await inviteCoach(call(users.admin, { email: users.coach.email, requestId: requestId('activate-invite') }));
  await acceptCoachInvitation(call(users.coach, { invitationToken: invitation.invitationToken }));
  const data = { coachUid: users.coach.uid, requestId: requestId('activate-coach') };
  const first = await activateCoach(call(users.admin, data));
  const retry = await activateCoach(call(users.admin, data));
  const secondKey = await activateCoach(call(users.admin, { ...data, requestId: requestId('activate-again') }));
  const sub = (await adminDb.doc(`subscriptions/${users.coach.uid}`).get()).data();
  assert.equal(first.accountStatus, 'active');
  assert.equal(retry.replayed, true);
  assert.equal(secondKey.alreadyActive, true);
  assert.equal(sub.status, 'trialing');
  assert.equal(sub.activeClientLimit, 5);
  assert.ok(Math.abs((sub.trialEndsAt.toMillis() - sub.trialStartedAt.toMillis()) - 30 * 24 * 60 * 60 * 1000) < 5000);
  assert.ok(sub.createdAt instanceof Timestamp);
});

test('activation is blocked until invitation acceptance', async () => {
  await reset();
  await expectCode(activateCoach(call(users.admin, { coachUid: users.coach.uid, requestId: requestId('activate-uninvited') })), 'not-found');
});

test('suspension and reactivation change account access but preserve commercial state', async () => {
  await reset();
  const invitation = await inviteCoach(call(users.admin, { email: users.coach.email, requestId: requestId('suspend-invite') }));
  await acceptCoachInvitation(call(users.coach, { invitationToken: invitation.invitationToken }));
  await activateCoach(call(users.admin, { coachUid: users.coach.uid, requestId: requestId('suspend-activate') }));
  const before = (await adminDb.doc(`subscriptions/${users.coach.uid}`).get()).data();
  await suspendCoach(call(users.admin, { coachUid: users.coach.uid, requestId: requestId('suspend-coach') }));
  assert.equal((await adminDb.doc(`coachAccounts/${users.coach.uid}`).get()).data().accountStatus, 'suspended');
  assert.ok((await adminAuth.getUser(users.coach.uid)).tokensValidAfterTime);
  await reactivateCoach(call(users.admin, { coachUid: users.coach.uid, requestId: requestId('reactivate-coach') }));
  const after = (await adminDb.doc(`subscriptions/${users.coach.uid}`).get()).data();
  assert.equal((await adminDb.doc(`coachAccounts/${users.coach.uid}`).get()).data().accountStatus, 'active');
  assert.equal(after.status, before.status);
  assert.equal(after.trialStartedAt.toMillis(), before.trialStartedAt.toMillis());
});

test('administrative queries expose coach metadata and aggregate counts, never sports records', async () => {
  await reset();
  const coaches = await listCoaches(call(users.admin, { requestId: requestId('list-coaches') }));
  const counts = await listActiveClientCounts(call(users.admin, { requestId: requestId('list-counts') }));
  assert.equal(coaches.coaches.some(row => row.coachUid === 'coach-existing'), true);
  assert.equal(Object.hasOwn(coaches.coaches[0], 'trainingRecords'), false);
  assert.equal(Object.hasOwn(coaches.coaches[0], 'profile'), false);
  assert.deepEqual(counts.coaches, [{ coachUid: 'coach-existing', activeClientCount: 1 }]);
  await assertFails(getDoc(doc(rulesEnv.authenticatedContext(users.admin.uid).firestore(), 'trainingRecords/synthetic-person-1/sessions/synthetic-session-1')));
});

test('commercial state is separately mutable and trial cannot be restarted manually', async () => {
  await reset();
  const result = await updateCommercialState(call(users.admin, {
    coachUid: 'coach-existing', status: 'past_due', planKey: 'starter', requestId: requestId('commercial-update')
  }));
  assert.equal(result.status, 'past_due');
  assert.equal(result.activeClientLimit, 10);
  assert.equal((await adminDb.doc('coachAccounts/coach-existing').get()).data().accountStatus, 'active');
  await expectCode(updateCommercialState(call(users.admin, {
    coachUid: 'coach-existing', status: 'trialing', planKey: 'trial', requestId: requestId('commercial-trial-reset')
  })), 'failed-precondition');
});

test('sensitive mutations and read operations create metadata-only audit records', async () => {
  await reset();
  const invitation = await inviteCoach(call(users.admin, { email: users.coach.email, requestId: requestId('audit-invite') }));
  await acceptCoachInvitation(call(users.coach, { invitationToken: invitation.invitationToken }));
  await activateCoach(call(users.admin, { coachUid: users.coach.uid, requestId: requestId('audit-activate') }));
  await listCoaches(call(users.admin, { requestId: requestId('audit-list') }));
  const audits = await adminDb.collection('adminAudit').get();
  const actions = audits.docs.map(snapshot => snapshot.data().action);
  assert.ok(actions.includes('coach.invited'));
  assert.ok(actions.includes('coach.invitation.accepted'));
  assert.ok(actions.includes('coach.activated'));
  assert.ok(actions.includes('admin.coaches.listed'));
  for (const snapshot of audits.docs) {
    const row = snapshot.data();
    assert.equal(Object.hasOwn(row, 'trainingRecords'), false);
    assert.equal(Object.hasOwn(row, 'profile'), false);
    assert.equal(Object.hasOwn(row, 'invitationToken'), false);
  }
});
