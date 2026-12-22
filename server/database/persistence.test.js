const assert = require('node:assert/strict');
const { once } = require('node:events');
const test = require('node:test');
const app = require('./app');
const Dealerships = require('./dealership');
const Reviews = require('./review');
const { seedDealerships } = require('./seed-dealerships');
const { dealerships } = require('./data/dealerships.json');

test('rerunning the seed inserts missing dealerships and preserves existing rows', async (t) => {
  const existing = { ...dealerships[0], full_name: 'Updated dealership name' };
  const rows = new Map([[existing.id, existing]]);
  assert.equal(new Set(dealerships.map(({ id }) => id)).size, dealerships.length);
  const originalIndex = Dealerships.collection.createIndex;
  const originalUpdate = Dealerships.updateOne;
  t.after(() => {
    Dealerships.collection.createIndex = originalIndex;
    Dealerships.updateOne = originalUpdate;
  });
  Dealerships.collection.createIndex = async (keys, options) => {
    assert.deepEqual(keys, { id: 1 });
    assert.equal(options.unique, true);
  };
  Dealerships.updateOne = async (filter, update, options) => {
    assert.equal(options.upsert, true);
    assert.equal(update.$setOnInsert.id, filter.id);
    assert.deepEqual(Object.keys(update), ['$setOnInsert']);
    if (!rows.has(filter.id)) {
      rows.set(filter.id, update.$setOnInsert);
    }
  };
  await seedDealerships();
  await seedDealerships();
  assert.equal(rows.size, dealerships.length);
  assert.equal(rows.get(existing.id).full_name, 'Updated dealership name');
});

test('the review endpoint creates the first review and continues existing IDs', async (t) => {
  const originalFind = Reviews.findOne;
  const originalSave = Reviews.prototype.save;
  let latest = null;
  Reviews.findOne = () => ({
    sort: async (sort) => {
      assert.deepEqual(sort, { id: -1 });
      return latest;
    },
  });
  Reviews.prototype.save = async function () {
    await this.validate();
    latest = this;
    return this;
  };
  const server = app.listen(0, '127.0.0.1');
  t.after(() => {
    Reviews.findOne = originalFind;
    Reviews.prototype.save = originalSave;
    server.close();
  });
  await once(server, 'listening');
  const url = 'http://127.0.0.1:' + server.address().port + '/insert_review';
  const review = {
    name: 'reviewer',
    dealership: 1,
    review: 'Synthetic review',
    purchase: false,
    purchase_date: '2026-12-22',
    car_make: 'Example',
    car_model: 'Example',
    car_year: 2026,
  };
  for (const id of [1, 2]) {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Connection: 'close' },
      body: JSON.stringify(review),
    });
    assert.equal(response.status, 200);
    assert.equal((await response.json()).id, id);
  }
});
