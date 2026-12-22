// The MongoDB image runs this script only when initializing a fresh volume.
const password = process.env.MONGO_APP_PASSWORD;
if (!password?.trim()) {
  throw new Error('MONGO_APP_PASSWORD is required to initialize the dealership account.');
}

db.getSiblingDB('dealershipsDB').createUser({
  user: 'dealership_app',
  pwd: password,
  roles: [{ role: 'readWrite', db: 'dealershipsDB' }],
});
