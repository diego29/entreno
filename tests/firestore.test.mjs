import { before, after, beforeEach, test } from 'node:test';
import { readFileSync } from 'node:fs';
import { initializeTestEnvironment, assertFails, assertSucceeds } from '@firebase/rules-unit-testing';
import { collection, deleteDoc, doc, getDoc, getDocs, query, setDoc, updateDoc, where } from 'firebase/firestore';

let env;
before(async () => {
  env = await initializeTestEnvironment({
    projectId: 'demo-reps',
    firestore: { rules: readFileSync('public/firestore.rules', 'utf8') }
  });
});
after(async () => { if (env) await env.cleanup(); });
beforeEach(async () => { await env.clearFirestore(); });

const db = (uid, provider = 'google.com') => env.authenticatedContext(uid, {
  firebase: { sign_in_provider: provider }
}).firestore();
const anonymous = () => db('anonymous-user', 'anonymous');
const unauth = () => env.unauthenticatedContext().firestore();
const ref = (store, path) => doc(store, path);
const trainerPath = 'meta/trainer';
const fixture = {
  own: 'client-linked', other: 'client-other', solo: 's_solo-user',
  code: 'A7K9Q2', wrongCode: 'B8M4R6'
};

async function seed() {
  await env.withSecurityRulesDisabled(async ctx => {
    const store = ctx.firestore();
    await setDoc(ref(store, trainerPath), { uid: 'coach-existing' });
    await setDoc(ref(store, `clients/${fixture.own}`), { name: 'Synthetic linked client', code: fixture.code });
    await setDoc(ref(store, `clients/${fixture.other}`), { name: 'Synthetic other client', code: fixture.wrongCode });
    await setDoc(ref(store, `clients/${fixture.solo}`), { name: 'Synthetic independent client', self: 'solo-user', solo: true, code: 'C2D5F8' });
    await setDoc(ref(store, 'links/linked-user'), { clientId: fixture.own, code: fixture.code });
    await setDoc(ref(store, `codes/${fixture.code}`), { clientId: fixture.own });
    await setDoc(ref(store, `codes/${fixture.wrongCode}`), { clientId: fixture.other });
    await setDoc(ref(store, `perfiles/${fixture.own}`), { v: 1, a: { objetivo: 'synthetic' } });
    await setDoc(ref(store, `perfiles/${fixture.other}`), { v: 1, a: { objetivo: 'synthetic-other' } });
    await setDoc(ref(store, `logs/log-${fixture.own}`), { clientId: fixture.own, note: 'synthetic' });
    await setDoc(ref(store, `logs/log-${fixture.other}`), { clientId: fixture.other, note: 'synthetic-other' });
    await setDoc(ref(store, `sessions/session-${fixture.own}`), { clientId: fixture.own, date: '2026-01-01' });
    await setDoc(ref(store, `sessions/session-${fixture.other}`), { clientId: fixture.other, date: '2026-01-02' });
    await setDoc(ref(store, `privnotes/${fixture.own}`), { note: 'trainer-private synthetic note' });
    await setDoc(ref(store, 'push/client-linked/devices/device-a'), { token: 'synthetic-client-token' });
    await setDoc(ref(store, 'push/trainer/devices/device-coach'), { token: 'synthetic-coach-token' });
  });
}

test('Google account cannot claim an empty trainer role', async () => {
  await assertFails(setDoc(ref(db('outsider'), trainerPath), { uid: 'outsider' }));
});

test('existing trainer retains access; outsider cannot read another client', async () => {
  await seed();
  await assertSucceeds(getDoc(ref(db('coach-existing'), `clients/${fixture.own}`)));
  await assertFails(getDoc(ref(db('outsider'), `clients/${fixture.own}`)));
});

test('trainer role cannot be overwritten or deleted by clients or coach', async () => {
  await seed();
  for (const uid of ['coach-existing', 'linked-user', 'outsider']) {
    await assertFails(setDoc(ref(db(uid), trainerPath), { uid }));
    await assertFails(deleteDoc(ref(db(uid), trainerPath)));
  }
});

test('links are private to their owner and trainer; wrong code cannot link accounts', async () => {
  await seed();
  await assertSucceeds(getDoc(ref(db('linked-user'), 'links/linked-user')));
  await assertSucceeds(getDoc(ref(db('coach-existing'), 'links/linked-user')));
  await assertFails(getDoc(ref(db('outsider'), 'links/linked-user')));
  await assertSucceeds(setDoc(ref(db('new-user'), 'links/new-user'), { clientId: fixture.own, code: fixture.code }));
  await assertFails(setDoc(ref(db('wrong-user'), 'links/wrong-user'), { clientId: fixture.own, code: fixture.wrongCode }));
  await assertFails(setDoc(ref(db('wrong-user'), 'links/wrong-user'), { clientId: fixture.other, code: 'not-the-client-code' }));
  await assertFails(updateDoc(ref(db('linked-user'), 'links/linked-user'), { code: fixture.wrongCode }));
  await assertSucceeds(deleteDoc(ref(db('linked-user'), 'links/linked-user')));
  await assertFails(deleteDoc(ref(db('outsider'), 'links/new-user')));
  await assertSucceeds(deleteDoc(ref(db('coach-existing'), 'links/new-user')));
});

test('codes can be fetched by signed-in users but cannot be listed or written by clients', async () => {
  await seed();
  await assertSucceeds(getDoc(ref(db('outsider'), `codes/${fixture.code}`)));
  await assertSucceeds(getDoc(ref(anonymous(), `codes/${fixture.code}`)));
  await assertFails(getDocs(collection(db('outsider'), 'codes')));
  await assertFails(setDoc(ref(db('outsider'), 'codes/NEW123'), { clientId: fixture.other }));
  await assertSucceeds(setDoc(ref(db('coach-existing'), 'codes/NEW123'), { clientId: fixture.other }));
  await assertFails(getDoc(ref(unauth(), `codes/${fixture.code}`)));
});

test('linked client can access its own profile but not another profile; independent client profile is denied', async () => {
  await seed();
  await assertSucceeds(getDoc(ref(db('linked-user'), `perfiles/${fixture.own}`)));
  await assertSucceeds(setDoc(ref(db('linked-user'), `perfiles/${fixture.own}`), { v: 2, a: {} }));
  await assertFails(getDoc(ref(db('linked-user'), `perfiles/${fixture.other}`)));
  await assertFails(setDoc(ref(db('linked-user'), `perfiles/${fixture.other}`), { v: 2 }));
  await assertFails(deleteDoc(ref(db('linked-user'), `perfiles/${fixture.other}`)));
  await assertSucceeds(deleteDoc(ref(db('linked-user'), `perfiles/${fixture.own}`)));
  await assertFails(getDoc(ref(db('solo-user'), `perfiles/${fixture.solo}`)));
  await assertFails(setDoc(ref(db('solo-user'), `perfiles/${fixture.solo}`), { v: 2, a: {} }));
  await assertSucceeds(getDoc(ref(db('coach-existing'), `perfiles/${fixture.other}`)));
  await assertSucceeds(setDoc(ref(db('coach-existing'), `perfiles/${fixture.other}`), { v: 2 }));
});

test('logs and sessions are scoped to a linked client; clients cannot alter or erase records', async () => {
  await seed();
  for (const collectionName of ['logs', 'sessions']) {
    const ownPath = `${collectionName}/${collectionName === 'logs' ? 'log-' : 'session-'}${fixture.own}`;
    const otherPath = `${collectionName}/${collectionName === 'logs' ? 'log-' : 'session-'}${fixture.other}`;
    await assertSucceeds(getDoc(ref(db('linked-user'), ownPath)));
    await assertFails(getDoc(ref(db('linked-user'), otherPath)));
    await assertFails(updateDoc(ref(db('linked-user'), ownPath), { clientId: fixture.other }));
    await assertFails(deleteDoc(ref(db('linked-user'), ownPath)));
    await assertFails(updateDoc(ref(db('linked-user'), otherPath), { note: 'tampered' }));
    await assertFails(deleteDoc(ref(db('linked-user'), otherPath)));
    await assertFails(setDoc(ref(db('linked-user'), `${collectionName}/forged-${collectionName}`), { clientId: fixture.other }));
    await assertSucceeds(setDoc(ref(db('linked-user'), `${collectionName}/new-${collectionName}`), { clientId: fixture.own }));
    await assertSucceeds(getDoc(ref(db('coach-existing'), otherPath)));
    await assertSucceeds(setDoc(ref(db('coach-existing'), `${collectionName}/coach-new-${collectionName}`), { clientId: fixture.other }));
  }
  await assertFails(getDocs(query(collection(db('linked-user'), 'logs'), where('clientId', '==', fixture.other))));
  await assertSucceeds(getDocs(query(collection(db('linked-user'), 'logs'), where('clientId', '==', fixture.own))));
});

test('clients can create and update only their independent client document', async () => {
  await seed();
  await assertSucceeds(getDoc(ref(db('solo-user'), `clients/${fixture.solo}`)));
  await assertSucceeds(updateDoc(ref(db('solo-user'), `clients/${fixture.solo}`), { name: 'Synthetic updated', solo: true, self: 'solo-user' }));
  await assertFails(updateDoc(ref(db('solo-user'), `clients/${fixture.solo}`), { self: 'outsider' }));
  await assertFails(setDoc(ref(db('solo-user'), `clients/${fixture.own}`), { self: 'solo-user', solo: true }));
  await assertFails(updateDoc(ref(db('linked-user'), `clients/${fixture.other}`), { name: 'tampered' }));
  await assertFails(deleteDoc(ref(db('linked-user'), `clients/${fixture.other}`)));
  await assertFails(deleteDoc(ref(db('solo-user'), `clients/${fixture.solo}`)));
  await assertFails(getDoc(ref(db('outsider'), `clients/${fixture.solo}`)));
  await assertFails(setDoc(ref(db('new-solo-password', 'password'), 'clients/s_new-solo-password'), { self: 'new-solo-password', solo: true }));
  await assertSucceeds(setDoc(ref(db('new-solo'), 'clients/s_new-solo'), { self: 'new-solo', solo: true }));
  await assertFails(setDoc(ref(db('anonymous-user', 'anonymous'), 'clients/s_anonymous-user'), { self: 'anonymous-user', solo: true }));
  await assertSucceeds(updateDoc(ref(db('coach-existing'), `clients/${fixture.own}`), { name: 'Synthetic coach edit' }));
  await assertFails(getDoc(ref(unauth(), `clients/${fixture.own}`)));
});

test('private notes are trainer-only, including writes and deletes', async () => {
  await seed();
  const path = `privnotes/${fixture.own}`;
  for (const store of [db('linked-user'), db('outsider'), anonymous(), unauth()]) {
    await assertFails(getDoc(ref(store, path)));
    await assertFails(setDoc(ref(store, path), { note: 'attempt' }));
    await assertFails(deleteDoc(ref(store, path)));
  }
  await assertSucceeds(getDoc(ref(db('coach-existing'), path)));
  await assertSucceeds(setDoc(ref(db('coach-existing'), path), { note: 'updated synthetic' }));
  await assertSucceeds(deleteDoc(ref(db('coach-existing'), path)));
});

test('push device writes are scoped to trainer or the linked client; reads are denied', async () => {
  await seed();
  const ownDevice = 'push/client-linked/devices/device-b';
  const otherDevice = 'push/client-other/devices/device-b';
  const trainerDevice = 'push/trainer/devices/device-b';
  await assertSucceeds(setDoc(ref(db('linked-user'), ownDevice), { token: 'synthetic-own' }));
  await assertFails(setDoc(ref(db('linked-user'), otherDevice), { token: 'synthetic-other' }));
  await assertFails(setDoc(ref(db('linked-user'), trainerDevice), { token: 'synthetic-trainer' }));
  await assertSucceeds(setDoc(ref(db('coach-existing'), trainerDevice), { token: 'synthetic-trainer' }));
  await assertFails(getDoc(ref(db('coach-existing'), trainerDevice)));
  await assertFails(getDoc(ref(db('linked-user'), ownDevice)));
  await assertFails(getDoc(ref(unauth(), ownDevice)));
  await assertFails(setDoc(ref(anonymous(), ownDevice), { token: 'synthetic-anon' }));
});

test('anonymous users can link with the exact bearer code; unauthenticated users cannot', async () => {
  await seed();
  await assertSucceeds(setDoc(ref(anonymous(), 'links/anonymous-user'), { clientId: fixture.own, code: fixture.code }));
  await assertSucceeds(getDoc(ref(anonymous(), `clients/${fixture.own}`)));
  await assertFails(setDoc(ref(unauth(), 'links/unauthenticated'), { clientId: fixture.own, code: fixture.code }));
});
