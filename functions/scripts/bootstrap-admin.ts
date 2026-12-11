import { bootstrapInitialAdmin } from '../src/admin-service';

async function main() {
  const uid = process.env.INITIAL_ADMIN_UID;
  if (!uid) throw new Error('Define INITIAL_ADMIN_UID con el UID sintético del Auth Emulator.');
  const result = await bootstrapInitialAdmin(uid);
  process.stdout.write(`${JSON.stringify(result)}\n`);
}

main().catch(error => {
  process.stderr.write(`${error instanceof Error ? error.message : 'Bootstrap fallido.'}\n`);
  process.exitCode = 1;
});
