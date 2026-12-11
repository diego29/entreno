import {
  assertDemoMigrationEnvironment, executeLegacyMigration, listMigrationErrors,
  previewLegacyMigration, reconcileLegacyMigration, rollbackLegacyMigration
} from '../src/migration-service';

function arg(name: string, fallback?: string): string | undefined {
  const index = process.argv.indexOf(name);
  return index < 0 ? fallback : process.argv[index + 1];
}
function integer(name: string, fallback: number): number {
  const value = Number(arg(name, String(fallback)));
  if (!Number.isInteger(value) || value < 1) throw new Error(`${name} debe ser entero positivo.`);
  return value;
}

async function main() {
  assertDemoMigrationEnvironment();
  const runId = arg('--run-id');
  const coachUid = arg('--legacy-coach');
  const pageSize = integer('--page-size', 40);
  let result: unknown;
  if (process.argv.includes('--dry-run')) {
    if (!coachUid) throw new Error('--legacy-coach es obligatorio.');
    result = await previewLegacyMigration({ legacyCoachUid: coachUid, pageSize });
  } else if (process.argv.includes('--apply') || process.argv.includes('--resume')) {
    if (!coachUid || !runId) throw new Error('--legacy-coach y --run-id son obligatorios.');
    result = await executeLegacyMigration({ legacyCoachUid: coachUid, runId, pageSize, maxPages: integer('--max-pages', 1000000) });
  } else if (process.argv.includes('--rollback')) {
    if (!runId) throw new Error('--run-id es obligatorio.');
    result = await rollbackLegacyMigration(runId, pageSize);
  } else if (process.argv.includes('--reconcile')) {
    if (!runId) throw new Error('--run-id es obligatorio.');
    result = await reconcileLegacyMigration(runId, pageSize);
  } else if (process.argv.includes('--errors')) {
    if (!runId) throw new Error('--run-id es obligatorio.');
    result = await listMigrationErrors(runId, pageSize);
  } else {
    throw new Error('Selecciona --dry-run, --apply, --resume, --rollback, --reconcile o --errors.');
  }
  process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
}

main().catch(error => {
  process.stderr.write(`${error instanceof Error ? error.message : 'migration-failed'}\n`);
  process.exitCode = 1;
});
