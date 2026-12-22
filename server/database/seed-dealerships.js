const mongoose = require('mongoose');
const Dealerships = require('./dealership');
const { connectDatabase } = require('./connection');
const { dealerships } = require('./data/dealerships.json');

async function seedDealerships() {
  // Ensure id-based upserts cannot create duplicate dealerships.
  await Dealerships.collection.createIndex({ id: 1 }, { unique: true });
  for (const dealership of dealerships) {
    await Dealerships.updateOne(
      { id: dealership.id },
      { $setOnInsert: dealership },
      { upsert: true, setDefaultsOnInsert: false }
    );
  }
}

if (require.main === module) {
  async function run() {
    try {
      await connectDatabase();
      await seedDealerships();
      console.log('Dealership reference data is ready.');
    } finally {
      await mongoose.disconnect();
    }
  }

  run().catch((error) => {
    console.error('Dealership seed failed:', error.code ?? error.name);
    process.exitCode = 1;
  });
}

module.exports = { seedDealerships };
