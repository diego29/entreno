import { onCall } from 'firebase-functions/v2/https';
import {
  acceptCoachInvitation, activateCoach, configureSubscriptionPlan, inviteCoach, listActiveClientCounts,
  listAdminAudit, listCoaches, listSubscriptionPlans, reactivateCoach, reconcileActiveClientCount, revokeAdministrator, suspendCoach, updateCommercialState
} from './admin-service';
import {
  archiveClient, inviteClient, makeClientIndependent, reactivateClient,
  redeemClientInvitation, revokeClientInvitation
} from './client-service';

const callableOptions = { region: 'us-central1' } as const;

export const adminInviteCoach = onCall(callableOptions, inviteCoach);
export const acceptCoachInvitationCall = onCall(callableOptions, acceptCoachInvitation);
export const adminActivateCoach = onCall(callableOptions, activateCoach);
export const adminSuspendCoach = onCall(callableOptions, suspendCoach);
export const adminReactivateCoach = onCall(callableOptions, reactivateCoach);
export const adminRevokeAdministrator = onCall(callableOptions, revokeAdministrator);
export const adminUpdateCommercialState = onCall(callableOptions, updateCommercialState);
export const adminConfigureSubscriptionPlan = onCall(callableOptions, configureSubscriptionPlan);
export const adminReconcileActiveClientCount = onCall(callableOptions, reconcileActiveClientCount);
export const adminListCoaches = onCall(callableOptions, listCoaches);
export const adminListActiveClientCounts = onCall(callableOptions, listActiveClientCounts);
export const adminListSubscriptionPlans = onCall(callableOptions, listSubscriptionPlans);
export const adminListAudit = onCall(callableOptions, listAdminAudit);
export const coachInviteClient = onCall(callableOptions, inviteClient);
export const coachRevokeClientInvitation = onCall(callableOptions, revokeClientInvitation);
export const redeemClientInvitationCall = onCall(callableOptions, redeemClientInvitation);
export const coachArchiveClient = onCall(callableOptions, archiveClient);
export const coachReactivateClient = onCall(callableOptions, reactivateClient);
export const clientMakeIndependent = onCall(callableOptions, makeClientIndependent);
