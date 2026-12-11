import { before, after, beforeEach, test } from 'node:test';
import { readFileSync } from 'node:fs';
import { initializeTestEnvironment, assertFails, assertSucceeds } from '@firebase/rules-unit-testing';
import { doc, getDoc, setDoc, deleteDoc } from 'firebase/firestore';

let env;
before(async () => {
  env = await initializeTestEnvironment({
    projectId: 'demo-reps',
    firestore: { rules: readFileSync('public/firestore.rules', 'utf8') }
  });
});
after(async () => { if (env) await env.cleanup(); });
beforeEach(async () => { await env.clearFirestore(); });
const db = uid => env.authenticatedContext(uid, {firebase:{sign_in_provider:'google.com'}}).firestore();
const trainer = d => doc(d, 'meta/trainer');
async function seed() {
  await env.withSecurityRulesDisabled(async ctx => {
    await setDoc(trainer(ctx.firestore()), {uid:'coach-existing'});
    await setDoc(doc(ctx.firestore(),'clients/client-a'), {name:'Synthetic'});
  });
}
test('Google account cannot claim an empty trainer role', async () => {
  await assertFails(setDoc(trainer(db('outsider')), {uid:'outsider'}));
});
test('existing trainer retains access; outsider cannot read client', async () => {
  await seed();
  await assertSucceeds(getDoc(doc(db('coach-existing'),'clients/client-a')));
  await assertFails(getDoc(doc(db('outsider'),'clients/client-a')));
});
test('trainer role cannot be overwritten or deleted by clients or coach', async () => {
  await seed();
  for (const uid of ['coach-existing','outsider']) {
    await assertFails(setDoc(trainer(db(uid)), {uid}));
    await assertFails(deleteDoc(trainer(db(uid))));
  }
});
