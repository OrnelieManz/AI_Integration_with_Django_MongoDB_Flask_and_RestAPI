const mongoose = require('mongoose');

function connectDatabase() {
  const password = process.env.MONGO_APP_PASSWORD;
  if (!password?.trim()) {
    return Promise.reject(new Error('Set MONGO_APP_PASSWORD before starting Express.'));
  }

  return mongoose.connect('mongodb://mongo_db:27017/', {
    dbName: 'dealershipsDB',
    authSource: 'dealershipsDB',
    user: 'dealership_app',
    pass: password,
  });
}

module.exports = { connectDatabase };
