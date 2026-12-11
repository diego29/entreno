import { before, after, beforeEach, test } from 'node:test';
import { readFileSync } from 'node:fs';
import { initializeTestEnvironment, assertFails, assertSucceeds } from '@firebase/rules-unit-testing';
import { collection, deleteDoc, doc, getDoc, getDocs, setDoc, Timestamp, updateDoc } from 'firebase/firestore';

let env;
before(async () => {
  env = await initializeTestEnvironment({
    projectId: 'demo-reps',
    firestore: { rules: readFileSync('public/firestore.rules', 'utf8') }
  });
});
after(async () => { if (env) await env.cleanup(); });
beforeEach(async () => { await env.clearFirestore(); });

const store = (uid, claims = {}) => env.authenticatedContext(uid, claims).firestore();
const noAuth = () => env.unauthenticatedContext().firestore();
const docAt = (db, path) => doc(db, path);
const ids = {
  admin: 'admin-synthetic', coachA: 'coach-a', coachB: 'coach-b', suspended: 'coach-suspended',
  expired: 'coach-expired', personA: 'person-a', personB: 'person-b', personIndependent: 'person-independent', suspendedPerson: 'person-suspended', expiredPerson: 'person-expired',
  googleUid: 'client-google', anonUid: 'client-anonymous', suspendedClientUid: 'client-suspended'
};

async function seed() {
  await env.withSecurityRulesDisabled(async context => {
    const db = context.firestore();
    const future = Timestamp.fromMillis(Date.now() + 30 * 24 * 60 * 60 * 1000);
    await setDoc(docAt(db, 'meta/trainer'), { uid: 'legacy-trainer' });
    await setDoc(docAt(db, `platformAdmins/${ids.admin}`), { active: true, role: 'platform-admin' });
    for (const coachUid of [ids.coachA, ids.coachB]) {
      await setDoc(docAt(db, `coachAccounts/${coachUid}`), { accountStatus: 'active' });
      await setDoc(docAt(db, `coachTenants/${coachUid}`), { displayName: `Synthetic ${coachUid}` });
    }
    await setDoc(docAt(db, `coachAccounts/${ids.suspended}`), { accountStatus: 'suspended' });
    await setDoc(docAt(db, `coachTenants/${ids.suspended}`), { displayName: 'Synthetic suspended tenant' });
    await setDoc(docAt(db, `subscriptions/${ids.coachA}`), { status: 'trialing', trialDays: 30, trialEndsAt: future, activeClientLimit: 5 });
    await setDoc(docAt(db, `subscriptions/${ids.coachB}`), { status: 'active', periodEndsAt: future, plan: 'synthetic-tier' });
    await setDoc(docAt(db, `subscriptions/${ids.suspended}`), { status: 'active', periodEndsAt: future, plan: 'synthetic-tier' });
    await setDoc(docAt(db, `coachAccounts/${ids.expired}`), { accountStatus: 'active' });
    await setDoc(docAt(db, `coachTenants/${ids.expired}`), { displayName: 'Synthetic expired tenant' });
    await setDoc(docAt(db, `subscriptions/${ids.expired}`), { status: 'trialing', trialEndsAt: Timestamp.fromMillis(Date.now() - 1000) });
    await setDoc(docAt(db, `coachTenants/${ids.coachA}/memberships/${ids.personA}`), { personId: ids.personA, status: 'active' });
    await setDoc(docAt(db, `coachTenants/${ids.coachB}/memberships/${ids.personB}`), { personId: ids.personB, status: 'active' });
    await setDoc(docAt(db, `coachTenants/${ids.suspended}/memberships/${ids.suspendedPerson}`), { personId: ids.suspendedPerson, status: 'active' });
    await setDoc(docAt(db, `coachTenants/${ids.expired}/memberships/${ids.expiredPerson}`), { personId: ids.expiredPerson, status: 'active' });
    await setDoc(docAt(db, `people/${ids.personA}`), { createdAt: 1, status: 'active' });
    await setDoc(docAt(db, `people/${ids.personB}`), { createdAt: 2, status: 'active' });
    await setDoc(docAt(db, `people/${ids.personIndependent}`), { createdAt: 5, status: 'active' });
    await setDoc(docAt(db, `people/${ids.suspendedPerson}`), { createdAt: 3, status: 'active' });
    await setDoc(docAt(db, `people/${ids.expiredPerson}`), { createdAt: 4, status: 'active' });
    await setDoc(docAt(db, `authIdentityMap/${ids.googleUid}`), { personId: ids.personA, status: 'active', provider: 'google.com' });
    await setDoc(docAt(db, `authIdentityMap/${ids.anonUid}`), { personId: ids.personB, status: 'active', provider: 'anonymous' });
    await setDoc(docAt(db, 'authIdentityMap/client-independent'), { personId: ids.personIndependent, status: 'active', provider: 'anonymous' });
    await setDoc(docAt(db, `authIdentityMap/${ids.suspendedClientUid}`), { personId: ids.suspendedPerson, status: 'active', provider: 'google.com' });
    await setDoc(docAt(db, 'authIdentityMap/client-expired'), { personId: ids.expiredPerson, status: 'active', provider: 'google.com' });
    await setDoc(docAt(db, `authIdentityMap/${ids.admin}`), { personId: ids.personA, status: 'active', provider: 'google.com' });
    await setDoc(docAt(db, `legacyIdentityMap/legacy-client-without-auth`), { personId: ids.personA, initialCoachUid: ids.coachA });
    await setDoc(docAt(db, `clientIdentities/${ids.personA}`), { displayName: 'Synthetic Client A' });
    await setDoc(docAt(db, `clientIdentities/${ids.personB}`), { displayName: 'Synthetic Client B' });
    await setDoc(docAt(db, `trainingProfiles/${ids.personA}`), { answers: { goal: 'synthetic-strength' } });
    await setDoc(docAt(db, `trainingProfiles/${ids.personB}`), { answers: { goal: 'synthetic-mobility' } });
    await setDoc(docAt(db, `trainingProfiles/${ids.suspendedPerson}`), { answers: { goal: 'synthetic-flexibility' } });
    await setDoc(docAt(db, `trainingRecords/${ids.personA}/sessions/session-a1`), { sessionId: 'session-a1', exerciseCount: 3 });
    await setDoc(docAt(db, `trainingRecords/${ids.personA}/logs/log-a1`), { sessionId: 'session-a1', repetitions: 8 });
    await setDoc(docAt(db, `trainingRecords/${ids.personB}/sessions/session-b1`), { sessionId: 'session-b1', exerciseCount: 2 });
    await setDoc(docAt(db, `trainingRecords/${ids.suspendedPerson}/sessions/session-s1`), { sessionId: 'session-s1', exerciseCount: 1 });
    await setDoc(docAt(db, `trainingRecords/${ids.expiredPerson}/sessions/session-e1`), { sessionId: 'session-e1', exerciseCount: 1 });
    await setDoc(docAt(db, `coachTenants/${ids.coachA}/clientPlans/${ids.personA}`), { revision: 1, plan: 'synthetic-plan-a' });
    await setDoc(docAt(db, `invitations/invite-synthetic`), { coachUid: ids.coachA, tokenHash: 'synthetic-hash', status: 'pending' });
    await setDoc(docAt(db, `adminAudit/audit-synthetic`), { action: 'coach-created', subjectUid: ids.coachA });
  });
}

test('coach A and coach B are isolated by tenant for memberships and sports data', async () => {
  await seed();
  const coachA = store(ids.coachA);
  const coachB = store(ids.coachB);
  await assertSucceeds(getDoc(docAt(coachA, `coachTenants/${ids.coachA}/memberships/${ids.personA}`)));
  await assertFails(getDoc(docAt(coachA, `coachTenants/${ids.coachB}/memberships/${ids.personB}`)));
  await assertSucceeds(getDoc(docAt(coachA, `trainingProfiles/${ids.personA}`)));
  await assertFails(getDoc(docAt(coachA, `trainingProfiles/${ids.personB}`)));
  await assertSucceeds(getDoc(docAt(coachB, `trainingRecords/${ids.personB}/sessions/session-b1`)));
  await assertFails(getDoc(docAt(coachB, `trainingRecords/${ids.personA}/sessions/session-a1`)));
  await assertFails(getDocs(collection(coachA, 'trainingProfiles')));
  await assertSucceeds(getDoc(docAt(coachA, `coachTenants/${ids.coachA}/clientPlans/${ids.personA}`)));
  await assertFails(setDoc(docAt(coachA, `coachTenants/${ids.coachB}/clientPlans/${ids.personB}`), { plan: 'cross-tenant' }));
});

test('legacy trainer authorization does not grant multicoach access and suspension revokes legacy access', async () => {
  await seed();
  const legacyCoach = store('legacy-trainer');
  await env.withSecurityRulesDisabled(async context => {
    await setDoc(docAt(context.firestore(), 'clients/legacy-only-synthetic'), { name: 'synthetic' });
  });
  await assertSucceeds(getDoc(docAt(legacyCoach, 'clients/legacy-only-synthetic')));
  await assertFails(getDoc(docAt(legacyCoach, `coachAccounts/${ids.coachA}`)));
  await assertFails(getDoc(docAt(legacyCoach, `trainingProfiles/${ids.personA}`)));
  await assertFails(getDoc(docAt(legacyCoach, 'adminAudit/audit-synthetic')));
  await assertFails(getDoc(docAt(legacyCoach, 'adminOperations/synthetic-operation')));
  await env.withSecurityRulesDisabled(async context => {
    await setDoc(docAt(context.firestore(), 'coachAccounts/legacy-trainer'), { accountStatus: 'suspended' });
  });
  await assertFails(getDoc(docAt(legacyCoach, 'clients/legacy-only-synthetic')));
  await env.withSecurityRulesDisabled(async context => {
    await setDoc(docAt(context.firestore(), 'coachAccounts/legacy-trainer'), { accountStatus: 'active' });
    await setDoc(docAt(context.firestore(), 'subscriptions/legacy-trainer'), {
      status: 'expired', trialEndsAt: Timestamp.fromMillis(Date.now() - 60_000)
    });
  });
  await assertFails(getDoc(docAt(legacyCoach, 'clients/legacy-only-synthetic')));
});

test('platform administrators with a client identity can access only their own sports data', async () => {
  await seed();
  const admin = store(ids.admin);
  await assertSucceeds(getDoc(docAt(admin, `platformAdmins/${ids.admin}`)));
  await assertSucceeds(getDoc(docAt(admin, `coachAccounts/${ids.coachA}`)));
  await assertSucceeds(getDoc(docAt(admin, `subscriptions/${ids.coachA}`)));
  await assertSucceeds(getDoc(docAt(admin, 'adminAudit/audit-synthetic')));
  await assertSucceeds(getDoc(docAt(admin, `people/${ids.personA}`)));
  await assertSucceeds(getDoc(docAt(admin, `clientIdentities/${ids.personA}`)));
  await assertSucceeds(getDoc(docAt(admin, `trainingProfiles/${ids.personA}`)));
  await assertSucceeds(getDoc(docAt(admin, `trainingRecords/${ids.personA}/sessions/session-a1`)));
  await assertSucceeds(getDoc(docAt(admin, `coachTenants/${ids.coachA}/clientPlans/${ids.personA}`)));
  await assertFails(getDoc(docAt(admin, `people/${ids.personB}`)));
  await assertFails(getDoc(docAt(admin, `clientIdentities/${ids.personB}`)));
  await assertFails(getDoc(docAt(admin, `trainingProfiles/${ids.personB}`)));
  await assertFails(getDoc(docAt(admin, `trainingRecords/${ids.personB}/sessions/session-b1`)));
  await assertFails(getDoc(docAt(admin, `coachTenants/${ids.coachB}/clientPlans/${ids.personB}`)));
  await assertSucceeds(setDoc(docAt(admin, `trainingRecords/${ids.personA}/sessions/session-admin-client`), { synthetic: true }));
  await assertFails(setDoc(docAt(admin, `trainingRecords/${ids.personB}/sessions/session-admin-cross-tenant`), { synthetic: true }));
});

test('clients retain their own history with Google or anonymous Auth and cannot read another person', async () => {
  await seed();
  const googleClient = store(ids.googleUid);
  const anonymousClient = store(ids.anonUid, { firebase: { sign_in_provider: 'anonymous' } });
  await assertSucceeds(getDoc(docAt(googleClient, `people/${ids.personA}`)));
  await assertSucceeds(getDoc(docAt(googleClient, `trainingRecords/${ids.personA}/sessions/session-a1`)));
  await assertSucceeds(setDoc(docAt(googleClient, `trainingRecords/${ids.personA}/sessions/session-a2`), { sessionId: 'session-a2' }));
  await assertFails(getDoc(docAt(googleClient, `trainingRecords/${ids.personB}/sessions/session-b1`)));
  await assertSucceeds(getDoc(docAt(anonymousClient, `trainingRecords/${ids.personB}/sessions/session-b1`)));
  await assertFails(getDoc(docAt(anonymousClient, `trainingRecords/${ids.personA}/sessions/session-a1`)));
  await assertFails(getDoc(docAt(noAuth(), `trainingRecords/${ids.personA}/sessions/session-a1`)));
  // Legacy clients without an Auth UID become accessible only after the trusted migration creates an identity map.
  await assertFails(getDoc(docAt(store('legacy-client-without-auth'), `trainingRecords/${ids.personA}/sessions/session-a1`)));
});

test('independent client owns their plan and cannot read another client plan', async () => {
  await seed();
  const db = store('client-independent', { firebase: { sign_in_provider: 'anonymous' } });
  await env.withSecurityRulesDisabled(async context => {
    await setDoc(docAt(context.firestore(), `people/${ids.personIndependent}/clientPlans/current`), { routine: ['synthetic-routine'] });
  });
  await assertSucceeds(getDoc(docAt(db, `people/${ids.personIndependent}/clientPlans/current`)));
  await assertSucceeds(setDoc(docAt(db, `people/${ids.personIndependent}/clientPlans/current`), { routine: ['updated-synthetic-routine'] }));
  await assertFails(getDoc(docAt(db, `people/${ids.personA}/clientPlans/current`)));
});

test('a suspended coach loses access even with an active subscription; client retains history', async () => {
  await seed();
  await assertFails(getDoc(docAt(store(ids.suspended), `trainingProfiles/${ids.suspendedPerson}`)));
  await assertFails(getDoc(docAt(store(ids.suspended), `trainingRecords/${ids.suspendedPerson}/sessions/session-s1`)));
  await assertSucceeds(getDoc(docAt(store(ids.suspendedClientUid), `trainingRecords/${ids.suspendedPerson}/sessions/session-s1`)));
  await assertFails(setDoc(docAt(store(ids.suspended), `coachTenants/${ids.suspended}/clientPlans/${ids.suspendedPerson}`), { plan: 'changed' }));
});

test('a coach with an expired subscription loses direct sports access while the client retains history', async () => {
  await seed();
  const coach = store(ids.expired);
  const client = store('client-expired');
  await assertFails(getDoc(docAt(coach, `trainingRecords/${ids.expiredPerson}/sessions/session-e1`)));
  await assertFails(getDoc(docAt(coach, `coachTenants/${ids.expired}/memberships/${ids.expiredPerson}`)));
  await env.withSecurityRulesDisabled(async context => {
    await setDoc(docAt(context.firestore(), `subscriptions/${ids.expired}`), {
      status: 'past_due', graceEndsAt: Timestamp.fromMillis(Date.now() + 60_000)
    }, { merge: true });
  });
  await assertSucceeds(getDoc(docAt(coach, `trainingRecords/${ids.expiredPerson}/sessions/session-e1`)));
  await env.withSecurityRulesDisabled(async context => {
    await setDoc(docAt(context.firestore(), `subscriptions/${ids.expired}`), {
      graceEndsAt: Timestamp.fromMillis(Date.now() - 1000)
    }, { merge: true });
  });
  await assertFails(getDoc(docAt(coach, `trainingRecords/${ids.expiredPerson}/sessions/session-e1`)));
  await assertSucceeds(getDoc(docAt(client, `trainingRecords/${ids.expiredPerson}/sessions/session-e1`)));
});

test('no client can self-assign admin or coach privileges or mutate identity and membership', async () => {
  await seed();
  const outsider = store('privilege-attacker', { platformAdmin: true, role: 'admin', coachUid: ids.coachA });
  await assertFails(getDoc(docAt(outsider, `platformAdmins/${ids.admin}`)));
  await assertFails(getDoc(docAt(outsider, 'adminAudit/audit-synthetic')));
  await assertFails(setDoc(docAt(outsider, 'platformAdmins/privilege-attacker'), { active: true }));
  await assertFails(setDoc(docAt(outsider, 'coachAccounts/privilege-attacker'), { accountStatus: 'active' }));
  await assertFails(setDoc(docAt(outsider, 'coachTenants/privilege-attacker'), { ownerUid: 'privilege-attacker' }));
  await assertFails(setDoc(docAt(outsider, 'authIdentityMap/privilege-attacker'), { personId: ids.personA, status: 'active' }));
  await assertFails(updateDoc(docAt(outsider, `coachTenants/${ids.coachA}/memberships/${ids.personA}`), { status: 'revoked' }));
  await assertFails(deleteDoc(docAt(outsider, `coachTenants/${ids.coachA}/memberships/${ids.personA}`)));
  await assertFails(setDoc(docAt(outsider, `coachTenants/${ids.coachA}/memberships/privilege-attacker`), { personId: 'privilege-attacker', status: 'active' }));
  await assertFails(setDoc(docAt(outsider, 'subscriptions/privilege-attacker'), { status: 'active', activeClientLimit: 999 }));
  await assertFails(setDoc(docAt(outsider, 'invitations/forged-invitation'), { coachUid: ids.coachA, status: 'used' }));
  await assertFails(setDoc(docAt(outsider, 'adminAudit/forged-event'), { action: 'admin-grant' }));
  await assertFails(getDoc(docAt(outsider, `authIdentityMap/${ids.googleUid}`)));
  await assertFails(getDoc(docAt(outsider, 'legacyIdentityMap/legacy-client-without-auth')));
});

test('invitation redemption and membership transitions are backend-only; coach and client cannot write membership docs', async () => {
  await seed();
  for (const db of [store(ids.coachA), store(ids.googleUid), store(ids.admin), store('external-user')]) {
    await assertFails(setDoc(docAt(db, 'invitations/new-invitation'), { coachUid: ids.coachA, tokenHash: 'synthetic' }));
    await assertFails(updateDoc(docAt(db, 'coachTenants/coach-a/memberships/person-a'), { status: 'revoked' }));
  }
  await assertFails(getDoc(docAt(store(ids.coachA), 'invitations/invite-synthetic')));
  await assertFails(getDoc(docAt(store(ids.googleUid), 'invitations/invite-synthetic')));
  await assertSucceeds(getDoc(docAt(store(ids.coachA), `subscriptions/${ids.coachA}`)));
  await assertFails(getDoc(docAt(store(ids.coachB), `subscriptions/${ids.coachA}`)));
  await assertFails(setDoc(docAt(store(ids.coachA), `subscriptions/${ids.coachA}`), { status: 'active', activeClientLimit: 999 }));
});

test('a client can read their own active relationship but cannot edit it', async () => {
  await seed();
  const client = store(ids.googleUid);
  await assertSucceeds(getDoc(docAt(client, `coachTenants/${ids.coachA}/memberships/${ids.personA}`)));
  await assertFails(updateDoc(docAt(client, `coachTenants/${ids.coachA}/memberships/${ids.personA}`), { status: 'revoked' }));
  await assertFails(getDoc(docAt(client, `coachTenants/${ids.coachB}/memberships/${ids.personB}`)));
});
