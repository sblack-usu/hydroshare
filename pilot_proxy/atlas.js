const pilotDB = db.getSiblingDB('pilot_reference')
pilotDB.createCollection('resources')
const resources = pilotDB.resources
const identity = doc['@id'] + ':generation1'
resources.insertMany(project(doc, identity, hydro))
resources.createSearchIndex('pilot', definition(hydro))
until(() => resources.getSearchIndexes()[0]?.queryable, 'index unavailable', 90000, 500)
let eligible = [identity]
const query = () => discover(resources, hydro, () => [...eligible], () => doc,
  {q:'Watershed', where:{kind:'GeoTIFF',west:{lte:-111.5},east:{gte:-111.5},
                          south:{lte:41.5},north:{gte:41.5}}})
until(() => query().cards.length === 1, 'missing reference', 30000, 500)
const result = query()
assert.equal(result.cards[0]._id,doc['@id'])
assert.equal(result.kind[0].count,1)
print('Atlas Local',db.version(),result.cards[0].title,result.kind)
eligible = []
assert.equal(query().cards.length,0)
assert.equal(query().total.length,0)
resources.deleteMany({identity})
assert.equal(resources.countDocuments({}),0)
print('Stale visibility denied and pilot rows removed')
