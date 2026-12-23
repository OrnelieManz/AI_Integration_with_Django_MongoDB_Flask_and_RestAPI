// The MongoDB image runs this script only when initializing a fresh volume.
const appPassword = process.env.MONGO_APP_PASSWORD;
if (typeof appPassword !== 'string' || appPassword.length === 0) {
  throw new Error('MONGO_APP_PASSWORD is required to initialize the dealership account.');
}

const result = db.getSiblingDB('dealershipsDB').runCommand({
  createUser: 'dealership_app',
  pwd: appPassword,
  roles: [{ role: 'readWrite', db: 'dealershipsDB' }],
});
if (result.ok !== 1) {
  throw new Error('MongoDB did not create the dealership application account.');
}
