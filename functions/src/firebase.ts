import { getApp, getApps, initializeApp } from 'firebase-admin/app';
import { getAuth } from 'firebase-admin/auth';
import { FieldValue, getFirestore, Timestamp } from 'firebase-admin/firestore';

export const app = getApps().length ? getApp() : initializeApp({ projectId: process.env.GCLOUD_PROJECT || 'demo-reps' });

export const auth = getAuth(app);
export const db = getFirestore(app);
export { FieldValue, Timestamp };
