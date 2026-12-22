const mongoose = require('mongoose');

function connectDatabase() {
  return mongoose.connect('mongodb://mongo_db:27017/', { dbName: 'dealershipsDB' });
}

module.exports = { connectDatabase };
