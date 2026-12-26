// Prints county and state lines for Washington and its neighbors, for basemap.py.
const t = require('topojson-client'), us = require('us-atlas/counties-10m.json');
const near = ['53', '41', '16'];
const pick = (layer, ids) => ({type: 'GeometryCollection', geometries: us.objects[layer].geometries.filter(g => ids.some(i => g.id.startsWith(i)))});
process.stdout.write(JSON.stringify({
  counties: t.mesh(us, pick('counties', ['53', '41']), (a, b) => a !== b && a.id.slice(0, 2) === b.id.slice(0, 2)).coordinates,
  borders: t.mesh(us, pick('states', near), (a, b) => a !== b).coordinates,
}));
