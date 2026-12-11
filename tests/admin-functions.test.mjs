import { before, after, test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash, randomBytes } from 'node:crypto';
import { initializeTestEnvironment, assertFails, assertSucceeds } from '@firebase/rules-unit-testing';
import { doc, getDoc, setDoc } from 'firebase/firestore';
import { app, auth as adminAuth, db as adminDb, Timestamp } from '../functions/lib/src/firebase.js';
import {
  acceptCoachInvitation, activateCoach, bootstrapInitialAdmin, configureSubscriptionPlan, inviteCoach,
  listActiveClientCounts, listAdminAudit, listCoaches, listSubscriptionPlans, reactivateCoach, reconcileActiveClientCount, revokeAdministrator,
  suspendCoach, updateCommercialState
} from '../functions/lib/src/admin-service.js';
import {
  archiveClient, inviteClient, makeClientIndependent, reactivateClient,
  redeemClientInvitation, revokeClientInvitation
} from '../functions/lib/src/client-service.js';

const projectId = 'demo-reps';
let rulesEnv;
const users = {
  admin: { uid: 'admin-primary', email: 'admin.primary@example.test' },
  admin2: { uid: 'admin-secondary', email: 'admin.secondary@example.test' },
  external: { uid: 'external-user', email: 'external@example.test' },
  unverified: { uid: 'unverified-user', email: 'unverified@example.test' },
  coach: { uid: 'coach-invitee', email: 'coach.invited@example.test' },
  wrongEmail: { uid: 'coach-wrong-email', email: 'different@example.test' },
  replay: { uid: 'coach-replay', email: 'another@example.test' },
  client1: { uid: 'client-synthetic-1', email: 'client1@example.test' },
  client2: { uid: 'client-synthetic-2', email: 'client2@example.test' },
  client3: { uid: 'client-synthetic-3', email: 'client3@example.test' },
  client4: { uid: 'client-synthetic-4', email: 'client4@example.test' },
  client5: { uid: 'client-synthetic-5', email: 'client5@example.test' },
  client6: { uid: 'client-synthetic-6', email: 'client6@example.test' },
  client7: { uid: 'client-synthetic-7', email: 'client7@example.test' },
  anonymous: { uid: 'client-anonymous-synthetic' },
  coachA: { uid: 'coach-transfer-a', email: 'coach.transfer.a@example.test' },
  coachB: { uid: 'coach-transfer-b', email: 'coach.transfer.b@example.test' }
};
const localPassword = randomBytes(24).toString('base64url');

async function ensureUser({ uid, email }, emailVerified = true) {
  const fields = { ...(email ? { email, password: localPassword } : {}), emailVerified, disabled: false };
  try { await adminAuth.getUser(uid); await adminAuth.updateUser(uid, fields); }
  catch { await adminAuth.createUser({ uid, ...fields }); }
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
    const now = Timestamp.now();
    await adminDb.doc('subscriptions/coach-existing').set({
      status: 'trialing', planKey: 'trial', activeClientLimit: 5,
      trialStartedAt: now, trialEndsAt: Timestamp.fromMillis(now.toMillis() + 30 * 24 * 60 * 60 * 1000), activeClientCount: 1
    });
    await adminDb.doc('coachTenants/coach-existing/memberships/synthetic-person-1').set({ status: 'active', personId: 'synthetic-person-1' });
    await adminDb.doc('people/synthetic-person-1').set({ activeCoachUid: 'coach-existing' });
    await adminDb.doc('authIdentityMap/client-existing').set({ personId: 'synthetic-person-1', status: 'active', provider: 'google.com' });
    await adminDb.doc('trainingRecords/synthetic-person-1/sessions/synthetic-session-1').set({ sessionId: 'synthetic-session-1', note: 'synthetic sports data' });
  }
}

function call(user, data = {}, overrides = {}) {
  return {
    auth: {
      uid: user.uid,
      token: { email: user.email, email_verified: true, firebase: { sign_in_provider: 'google.com' }, ...overrides }
    },
    data
  };
}

function requestId(value) { return `req-${value}-0001`; }

async function makeCoach(user, { accountStatus = 'active', planKey = 'trial', count = 0 } = {}) {
  const now = Timestamp.now();
  await adminDb.doc(`coachAccounts/${user.uid}`).set({ accountStatus, email: user.email, emailNormalized: user.email?.toLowerCase() });
  await adminDb.doc(`coachTenants/${user.uid}`).set({ ownerUid: user.uid, activeClientCount: count });
  await adminDb.doc(`subscriptions/${user.uid}`).set({
    status: planKey === 'trial' ? 'trialing' : 'active', planKey,
    activeClientLimit: planKey === 'trial' ? 5 : 10, activeClientCount: count,
    trialStartedAt: now, trialEndsAt: Timestamp.fromMillis(now.toMillis() + 30 * 24 * 60 * 60 * 1000)
  });
}

async function issueClientInvite(coach, label, data = {}) {
  return inviteClient(call(coach, { requestId: requestId(label), ...data }));
}

async function redeemClient(user, invite, label, data = {}, authOverrides = {}) {
  return redeemClientInvitation(call(user, {
    invitationToken: invite.invitationToken, requestId: requestId(label), shareHistory: true, ...data
  }, authOverrides));
}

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

test('plan and audit read APIs require an active administrator and return metadata only', async () => {
  await reset();
  await adminDb.doc('subscriptionPlans/starter').set({ planKey: 'starter', maxActiveClients: 10, graceDays: 7, enabled: true });
  const plans = await listSubscriptionPlans(call(users.admin, { requestId: requestId('list-plans') }));
  assert.deepEqual(plans.plans.find(plan => plan.planKey === 'starter'), { planKey: 'starter', maxActiveClients: 10, graceDays: 7, enabled: true });
  assert.deepEqual(plans.plans.find(plan => plan.planKey === 'trial'), { planKey: 'trial', maxActiveClients: 5, graceDays: 0, enabled: true });

  await listCoaches(call(users.admin, { requestId: requestId('seed-audit-read') }));
  const audit = await listAdminAudit(call(users.admin, { requestId: requestId('list-admin-audit') }));
  assert.ok(audit.events.some(event => event.action === 'admin.coaches.listed'));
  assert.ok(audit.events.some(event => event.action === 'admin.subscription-plans.listed'));
  assert.equal(Object.hasOwn(audit.events[0], 'invitationToken'), false);
  assert.equal(Object.hasOwn(audit.events[0], 'profile'), false);

  await expectCode(listSubscriptionPlans(call(users.external, { requestId: requestId('external-plans') })), 'permission-denied');
  await expectCode(listAdminAudit(call(users.external, { requestId: requestId('external-audit') })), 'permission-denied');
  await expectCode(listAdminAudit(call(users.admin, { requestId: requestId('bad-audit-size'), pageSize: 101 })), 'invalid-argument');
  await configureSubscriptionPlan(call(users.admin, {
    planKey: 'closed-plan', maxActiveClients: 3, graceDays: 0, enabled: false, requestId: requestId('disable-plan')
  }));
  await expectCode(updateCommercialState(call(users.admin, {
    coachUid: 'coach-existing', status: 'active', planKey: 'closed-plan',
    validUntil: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(), requestId: requestId('disabled-plan')
  })), 'failed-precondition');
});

test('commercial state is separately mutable and trial cannot be restarted manually', async () => {
  await reset();
  const result = await updateCommercialState(call(users.admin, {
    coachUid: 'coach-existing', status: 'past_due', planKey: 'starter', requestId: requestId('commercial-update')
  }));
  assert.equal(result.status, 'past_due');
  assert.equal(result.activeClientLimit, 10);
  assert.equal((await adminDb.doc('coachAccounts/coach-existing').get()).data().accountStatus, 'active');
  await adminDb.doc('subscriptions/coach-existing').update({ trialEndsAt: Timestamp.fromMillis(Date.now() - 1) });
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

test('client invitation secrets are random, stored only as hashes, expire within 48 hours and replay without revealing the token', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA);
  const request = { requestId: requestId('client-invite-secret'), expiresInHours: 48 };
  const first = await inviteClient(call(users.coachA, request));
  const replay = await inviteClient(call(users.coachA, request));
  assert.equal(first.invitationToken.length, 43);
  assert.equal(first.invitationId, createHash('sha256').update(first.invitationToken).digest('hex'));
  assert.equal(replay.invitationToken, null);
  assert.equal(replay.invitationId, first.invitationId);
  const doc = (await adminDb.doc(`invitations/${first.invitationId}`).get()).data();
  assert.equal(doc.status, 'pending');
  assert.equal(doc.expiresAt.toMillis() - Date.now() <= 48 * 60 * 60 * 1000, true);
  assert.equal(Object.hasOwn(doc, 'token'), false);
  assert.equal(JSON.stringify(doc).includes(first.invitationToken), false);
  const audit = (await adminDb.collection('adminAudit').get()).docs.map(snapshot => snapshot.data());
  assert.equal(audit.some(row => JSON.stringify(row).includes(first.invitationToken)), false);
  await assert.rejects(inviteClient(call(users.coachA, { requestId: requestId('client-invite-ttl'), expiresInHours: 49 })), error => error.code === 'invalid-argument');
});

test('client invitations reject expiry, revocation, reuse and repeated invalid attempts', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA);
  const expired = await issueClientInvite(users.coachA, 'client-expired');
  await adminDb.doc(`invitations/${expired.invitationId}`).update({ expiresAt: Timestamp.fromMillis(Date.now() - 1) });
  await expectCode(redeemClient(users.client1, expired, 'client-expired-redeem'), 'deadline-exceeded');
  const revoked = await issueClientInvite(users.coachA, 'client-revoked');
  await revokeClientInvitation(call(users.coachA, { invitationId: revoked.invitationId, requestId: requestId('client-revoke') }));
  await expectCode(redeemClient(users.client2, revoked, 'client-revoked-redeem'), 'permission-denied');
  const used = await issueClientInvite(users.coachA, 'client-used');
  const accepted = await redeemClient(users.client3, used, 'client-used-redeem');
  const replay = await redeemClient(users.client3, used, 'client-used-redeem');
  assert.equal(replay.replayed, true);
  assert.equal(replay.personId, accepted.personId);
  await expectCode(redeemClient(users.client3, used, 'client-used-second-key'), 'permission-denied');
  for (let i = 0; i < 10; i++) {
    await expectCode(redeemClient(users.anonymous, { invitationToken: randomBytes(32).toString('base64url') }, `bad-token-${i}`), 'permission-denied');
  }
  await expectCode(redeemClient(users.anonymous, { invitationToken: randomBytes(32).toString('base64url') }, 'bad-token-last'), 'resource-exhausted');
  await expectCode(redeemClient({ uid: 'unauthenticated' }, {}, 'no-auth'), 'unauthenticated');
});

test('client invitation redemption supports anonymous identities and simultaneous use is single-use', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA);
  const invite = await issueClientInvite(users.coachA, 'client-concurrent-one');
  const simultaneous = await Promise.allSettled([
    redeemClient(users.anonymous, invite, 'anon-redeem-a', {}, { firebase: { sign_in_provider: 'anonymous' }, email_verified: false }),
    redeemClient(users.anonymous, invite, 'anon-redeem-b', {}, { firebase: { sign_in_provider: 'anonymous' }, email_verified: false })
  ]);
  assert.equal(simultaneous.filter(result => result.status === 'fulfilled').length, 1);
  assert.equal(simultaneous.filter(result => result.status === 'rejected').length, 1);
  const map = (await adminDb.doc(`authIdentityMap/${users.anonymous.uid}`).get()).data();
  assert.equal(map.provider, 'anonymous');
  assert.equal((await adminDb.doc(`people/${map.personId}`).get()).data().activeCoachUid, users.coachA.uid);
});

test('trial admits five clients and denies the sixth; concurrent final-slot redemptions admit only one', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA);
  const five = [users.client1, users.client2, users.client3, users.client4, users.client5];
  const invites = await Promise.all(five.map((_, index) => issueClientInvite(users.coachA, `trial-five-invite-${index}`)));
  const sixthInvite = await issueClientInvite(users.coachA, 'trial-sixth-preissued');
  const accepted = await Promise.all(five.map((user, index) => redeemClient(user, invites[index], `trial-five-redeem-${index}`)));
  assert.equal(accepted.length, 5);
  assert.equal((await adminDb.collection(`coachTenants/${users.coachA.uid}/memberships`).where('status', '==', 'active').get()).size, 5);
  await expectCode(redeemClient(users.client6, sixthInvite, 'trial-sixth-redeem'), 'resource-exhausted');
  await assert.rejects(issueClientInvite(users.coachA, 'trial-sixth-invite'), error => error.code === 'resource-exhausted');

  await reset({ includeCoach: false });
  await makeCoach(users.coachA, { count: 4 });
  for (let i = 0; i < 4; i++) {
    await adminDb.doc(`coachTenants/${users.coachA.uid}/memberships/occupied-${i}`).set({ personId: `occupied-${i}`, status: 'active' });
  }
  const [left, right] = await Promise.all([
    issueClientInvite(users.coachA, 'last-slot-invite-left'), issueClientInvite(users.coachA, 'last-slot-invite-right')
  ]);
  const results = await Promise.allSettled([
    redeemClient(users.client6, left, 'last-slot-left'), redeemClient(users.client7, right, 'last-slot-right')
  ]);
  assert.equal(results.filter(result => result.status === 'fulfilled').length, 1);
  assert.equal(results.filter(result => result.status === 'rejected').length, 1);
  assert.equal((await adminDb.collection(`coachTenants/${users.coachA.uid}/memberships`).where('status', '==', 'active').get()).size, 5);
});

test('suspended or expired coaches cannot issue or redeem client invitations', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA, { accountStatus: 'suspended' });
  await assert.rejects(issueClientInvite(users.coachA, 'suspended-invite'), error => error.code === 'failed-precondition');
  await makeCoach(users.coachB);
  const expiredInvite = await issueClientInvite(users.coachB, 'expired-subscription-invite');
  await adminDb.doc(`subscriptions/${users.coachB.uid}`).update({ trialEndsAt: Timestamp.fromMillis(Date.now() - 1) });
  await expectCode(redeemClient(users.client1, expiredInvite, 'expired-subscription-redeem'), 'failed-precondition');
});

test('archiving frees a trial slot, reactivation checks capacity and active client count can be reconciled', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA, { count: 5 });
  for (let i = 0; i < 5; i++) {
    await adminDb.doc(`coachTenants/${users.coachA.uid}/memberships/person-${i}`).set({ personId: `person-${i}`, status: 'active' });
  }
  await adminDb.doc(`coachTenants/${users.coachA.uid}/memberships/archived-person`).set({ personId: 'archived-person', status: 'archived' });
  await archiveClient(call(users.coachA, { personId: 'person-0', requestId: requestId('archive-slot') }));
  const invite = await issueClientInvite(users.coachA, 'after-archive-invite');
  await redeemClient(users.client1, invite, 'after-archive-redeem');
  await assert.rejects(reactivateClient(call(users.coachA, { personId: 'archived-person', requestId: requestId('reactivate-full') })), error => error.code === 'resource-exhausted');
  await adminDb.doc(`coachTenants/${users.coachA.uid}`).update({ activeClientCount: 999 });
  await adminDb.doc(`subscriptions/${users.coachA.uid}`).update({ activeClientCount: 999 });
  const reconciled = await reconcileActiveClientCount(call(users.admin, { coachUid: users.coachA.uid, requestId: requestId('reconcile-count') }));
  const actual = (await adminDb.collection(`coachTenants/${users.coachA.uid}/memberships`).where('status', '==', 'active').get()).size;
  assert.equal(reconciled.activeClientCount, actual);
  assert.equal((await adminDb.doc(`subscriptions/${users.coachA.uid}`).get()).data().activeClientCount, actual);
});

test('administrators configure plan limits and update grace periods without changing account access', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA);
  const configured = await configureSubscriptionPlan(call(users.admin, {
    planKey: 'synthetic-plan', maxActiveClients: 3, graceDays: 4, requestId: requestId('configure-plan')
  }));
  assert.equal(configured.maxActiveClients, 3);
  const updated = await updateCommercialState(call(users.admin, {
    coachUid: users.coachA.uid, status: 'active', planKey: 'synthetic-plan',
    validUntil: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(), requestId: requestId('custom-plan-sub')
  }));
  assert.equal(updated.activeClientLimit, 3);
  const delinquent = await updateCommercialState(call(users.admin, {
    coachUid: users.coachA.uid, status: 'past_due', planKey: 'synthetic-plan', requestId: requestId('grace-state')
  }));
  assert.equal(delinquent.status, 'past_due');
  const sub = (await adminDb.doc(`subscriptions/${users.coachA.uid}`).get()).data();
  assert.equal(sub.graceDays, 4);
  assert.equal(sub.graceEndsAt.toMillis() > Date.now(), true);
  assert.equal((await adminDb.doc(`coachAccounts/${users.coachA.uid}`).get()).data().accountStatus, 'active');
  await issueClientInvite(users.coachA, 'inside-grace-window');
  await adminDb.doc(`subscriptions/${users.coachA.uid}`).update({ graceEndsAt: Timestamp.fromMillis(Date.now() - 1) });
  await assert.rejects(issueClientInvite(users.coachA, 'outside-grace-window'), error => error.code === 'failed-precondition');
  await assert.rejects(updateCommercialState(call(users.admin, {
    coachUid: users.coachA.uid, status: 'active', planKey: 'synthetic-plan',
    validUntil: new Date(Date.now() - 1).toISOString(), requestId: requestId('past-validity-date')
  })), error => error.code === 'invalid-argument');
  await updateCommercialState(call(users.admin, {
    coachUid: users.coachA.uid, status: 'active', planKey: 'synthetic-plan',
    validUntil: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(), requestId: requestId('restore-active-plan')
  }));
  const planClients = [users.client4, users.client5, users.client6, users.client7];
  const planInvites = await Promise.all(planClients.map((_, index) => issueClientInvite(users.coachA, `plan-client-invite-${index}`)));
  for (let index = 0; index < 3; index++) await redeemClient(planClients[index], planInvites[index], `plan-client-redeem-${index}`);
  await expectCode(redeemClient(planClients[3], planInvites[3], 'plan-client-redeem-over-limit'), 'resource-exhausted');
  await assert.rejects(configureSubscriptionPlan(call(users.admin, {
    planKey: 'trial', maxActiveClients: 6, graceDays: 0, requestId: requestId('alter-trial-limit')
  })), error => error.code === 'failed-precondition');
});

test('transferring coaches requires consent, is atomic, preserves client history and revokes the former coach', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA);
  await makeCoach(users.coachB);
  const firstInvite = await issueClientInvite(users.coachA, 'transfer-first-invite');
  const first = await redeemClient(users.client1, firstInvite, 'transfer-first-redeem');
  const historyRef = adminDb.doc(`trainingRecords/${first.personId}/sessions/session-preserved`);
  await historyRef.set({ sessionId: 'session-preserved', repetitions: 17 });
  const nextInvite = await issueClientInvite(users.coachB, 'transfer-next-invite');
  await expectCode(redeemClient(users.client1, nextInvite, 'transfer-without-consent', { shareHistory: false }), 'failed-precondition');
  const moved = await redeemClient(users.client1, nextInvite, 'transfer-with-consent', { shareHistory: true });
  assert.equal(moved.personId, first.personId);
  assert.equal((await adminDb.doc(`people/${first.personId}`).get()).data().activeCoachUid, users.coachB.uid);
  assert.equal((await adminDb.doc(`coachTenants/${users.coachA.uid}/memberships/${first.personId}`).get()).data().status, 'transferred');
  assert.equal((await historyRef.get()).data().repetitions, 17);
  const transferAudits = await adminDb.collection('adminAudit').where('action', '==', 'client.coach.transferred').get();
  assert.equal(transferAudits.size, 1);
  assert.equal(transferAudits.docs[0].data().historyShared, true);
  const clientDb = rulesEnv.authenticatedContext(users.client1.uid).firestore();
  const oldCoachDb = rulesEnv.authenticatedContext(users.coachA.uid).firestore();
  const newCoachDb = rulesEnv.authenticatedContext(users.coachB.uid).firestore();
  await assertSucceeds(getDoc(doc(clientDb, `trainingRecords/${first.personId}/sessions/session-preserved`)));
  await assertFails(getDoc(doc(oldCoachDb, `trainingRecords/${first.personId}/sessions/session-preserved`)));
  await assertSucceeds(getDoc(doc(newCoachDb, `trainingRecords/${first.personId}/sessions/session-preserved`)));
});

test('simultaneous transfers preserve exactly one active coach membership', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA);
  await makeCoach(users.coachB);
  await makeCoach(users.coach);
  const start = await redeemClient(users.client2, await issueClientInvite(users.coachA, 'parallel-start'), 'parallel-start-redeem');
  const [inviteB, inviteC] = await Promise.all([
    issueClientInvite(users.coachB, 'parallel-invite-b'), issueClientInvite(users.coach, 'parallel-invite-c')
  ]);
  const moved = await Promise.allSettled([
    redeemClient(users.client2, inviteB, 'parallel-transfer-b', { shareHistory: true }),
    redeemClient(users.client2, inviteC, 'parallel-transfer-c', { shareHistory: true })
  ]);
  assert.equal(moved.filter(row => row.status === 'fulfilled').length >= 1, true);
  const active = await adminDb.collectionGroup('memberships').where('personId', '==', start.personId).where('status', '==', 'active').get();
  assert.equal(active.size, 1);
  const owner = (await adminDb.doc(`people/${start.personId}`).get()).data().activeCoachUid;
  assert.equal(active.docs[0].ref.parent.parent.id, owner);
});

test('a client can become independent without losing history or identity ownership', async () => {
  await reset({ includeCoach: false });
  await makeCoach(users.coachA);
  const linked = await redeemClient(users.client3, await issueClientInvite(users.coachA, 'independent-link'), 'independent-link-redeem');
  const history = adminDb.doc(`trainingRecords/${linked.personId}/sessions/keep-session`);
  await history.set({ sessionId: 'keep-session', volume: 42 });
  const result = await makeClientIndependent(call(users.client3, { personId: linked.personId, requestId: requestId('make-independent') }));
  assert.equal(result.independent, true);
  assert.equal((await adminDb.doc(`people/${linked.personId}`).get()).data().activeCoachUid, undefined);
  assert.equal((await adminDb.doc(`coachTenants/${users.coachA.uid}/memberships/${linked.personId}`).get()).data().status, 'revoked');
  assert.equal((await history.get()).data().volume, 42);
  await assertFails(getDoc(doc(rulesEnv.authenticatedContext(users.coachA.uid).firestore(), `trainingRecords/${linked.personId}/sessions/keep-session`)));
  await assertSucceeds(getDoc(doc(rulesEnv.authenticatedContext(users.client3.uid).firestore(), `trainingRecords/${linked.personId}/sessions/keep-session`)));
});

test('client SDK cannot manipulate subscription limits, invitations, attempts or memberships', async () => {
  await reset({ includeCoach: false });
  const db = rulesEnv.authenticatedContext(users.client1.uid, { role: 'admin', activeClientLimit: 999 }).firestore();
  await assertFails(setDoc(doc(db, 'subscriptionPlans/synthetic-plan'), { maxActiveClients: 999 }));
  await assertFails(getDoc(doc(db, 'subscriptionPlans/trial')));
  await assertFails(setDoc(doc(db, 'invitations/forged-client-invitation'), { kind: 'client', status: 'pending' }));
  await assertFails(setDoc(doc(db, 'invitationAttempts/forged-attempt'), { count: 0 }));
  await assertFails(setDoc(doc(db, 'clientOperations/forged-operation'), { action: 'client.invitation.redeemed' }));
  await assertFails(setDoc(doc(db, 'coachTenants/coach-existing/memberships/forged-person'), { status: 'active' }));
});
