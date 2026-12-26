// Writes data/geo.json: Colorado's outline, county lines and nearby state borders.
const t=require('topojson-client'),u=require('us-atlas/counties-10m.json');const f=x=>x.map(l=>l.map(p=>[+p[1].toFixed(3),+p[0].toFixed(3)]));
const co=u.objects.counties.geometries.filter(g=>g.id.startsWith('08'));
const C=t.mesh(u,{type:'GeometryCollection',geometries:co},(a,b)=>a!==b).coordinates;
const O=t.feature(u,u.objects.states).features.find(x=>x.id==='08').geometry.coordinates.flat();
const near=['56','31','20','40','35','04','49','48'];const N=t.mesh(u,{type:'GeometryCollection',geometries:u.objects.states.geometries.filter(g=>near.includes(g.id))},(a,b)=>a!==b).coordinates;
const names=t.feature(u,{type:'GeometryCollection',geometries:co}).features.map(x=>{const r=(x.geometry.type=='Polygon'?x.geometry.coordinates[0]:x.geometry.coordinates[0][0]);const X=r.map(p=>p[0]),Y=r.map(p=>p[1]);return [x.properties.name,+((Math.min(...Y)+Math.max(...Y))/2).toFixed(3),+((Math.min(...X)+Math.max(...X))/2).toFixed(3)]});
require('fs').writeFileSync(require('path').join(__dirname,'..','data','geo.json'),JSON.stringify({counties:f(C),state:f(O),borders:f(N),names}))
