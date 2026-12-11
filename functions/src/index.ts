import { onCall } from 'firebase-functions/v2/https';
import {
  acceptCoachInvitation, activateCoach, inviteCoach, listActiveClientCounts,
  listCoaches, reactivateCoach, revokeAdministrator, suspendCoach, updateCommercialState
} from './admin-service';

const callableOptions = { region: 'us-central1' } as const;

export const adminInviteCoach = onCall(callableOptions, inviteCoach);
export const acceptCoachInvitationCall = onCall(callableOptions, acceptCoachInvitation);
export const adminActivateCoach = onCall(callableOptions, activateCoach);
export const adminSuspendCoach = onCall(callableOptions, suspendCoach);
export const adminReactivateCoach = onCall(callableOptions, reactivateCoach);
export const adminRevokeAdministrator = onCall(callableOptions, revokeAdministrator);
export const adminUpdateCommercialState = onCall(callableOptions, updateCommercialState);
export const adminListCoaches = onCall(callableOptions, listCoaches);
export const adminListActiveClientCounts = onCall(callableOptions, listActiveClientCounts);
