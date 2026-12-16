// Dependency-free UI bridge/DOM regression checks; not a real-client acceptance run.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
class Element {
  constructor() { this.children=[]; this.attributes={}; this.listeners={}; this.style={}; this.textContent=''; }
  append(child) { this.children.push(child); if(child.id) elements[child.id]=child; }
  replaceChildren() { this.children=[]; }
  setAttribute(key,value) { this.attributes[key]=value; }
  addEventListener(key,value) { this.listeners[key]=value; }
}
const elements = {};
for(const id of ['map','status','delivery','title','features','roi','legend','layer-details','detail','fit','in','out','left','right','up','down','basemap','basemap-status','basemap-diagnostics','basemap-credit']) elements[id]=new Element();
elements.basemap.value='usgs-topo';
elements['basemap-credit'].textContent='Original Topo contributor credit';
const sent=[], listeners={};
const parent={postMessage: (message, origin) => sent.push({message,origin})};
const window={parent,addEventListener:(key,fn)=>{listeners[key]=fn;},removeEventListener:(key)=>{delete listeners[key];}};
const document={getElementById:id=>elements[id],createElement:()=>new Element(),createElementNS:()=>new Element(),body:{scrollHeight:600,clientWidth:800}};
let fits=0, adds=0, removed=0, zooms=0, destroyed=0, received;
const mapEvents={};
const map={fitBounds:()=>{fits++;},removeLayer:()=>{removed++;},invalidateSize:()=>{},zoomIn:()=>{zooms++;},zoomOut:()=>{zooms--;},getSize:()=>({x:800,y:360}),panBy:()=>{},remove:()=>{destroyed++;}};
const removeLayer=map.removeLayer;
let lifecycleRemovals=0;
map.removeLayer=layer=>{
  removeLayer();
  if(layer && layer.removeListener){
    assert.equal(layer.listenersCleared,false,'Leaflet remove lifecycle must precede off()');
    layer.removeListener();lifecycleRemovals++;
  }
};
map.on=(event,fn)=>{mapEvents[event]=fn;};
map.getZoom=()=>12;
let tileRequests=0, tileHandlers={}, tileOptions, tileUrl;
let circleMarkers=0;
const circleMarker=(latlng,options)=>{circleMarkers++;assert.equal(options.radius,6);assert.equal(options.fillOpacity,.8);return {};};
const L={circleMarker,tileLayer:(url,options)=>{tileRequests++;tileUrl=url;tileOptions=options;tileHandlers={};return {on:(event,fn)=>{tileHandlers[event]=fn;},off:()=>{tileHandlers={};},addTo:()=>{tileHandlers.loading();}};},map:()=>map,geoJSON:(data,options)=>{received=data; assert.equal(options.style().fillRule,'evenodd');for(const f of data.features){if(f.geometry.type==='Point')options.pointToLayer(f,{lat:f.geometry.coordinates[1],lng:f.geometry.coordinates[0]});} return {addTo:()=>{assert(fits>0);adds++;}};},rectangle:()=>({addTo:()=>{assert(fits>0);}})};
const makeTiles=L.tileLayer;
L.tileLayer=(url,options)=>{
  const tiles=makeTiles(url,options);
  tiles.listenersCleared=false;tiles.removed=false;
  // Model Leaflet's once('remove') cleanup and event subscription lifetime.
  tiles.removeListener=()=>{tiles.removed=true;};
  const off=tiles.off;
  tiles.off=()=>{
    assert.equal(tiles.removed,true,'off() must not delete internal cleanup before remove');
    tiles.listenersCleared=true;off();
  };
  return tiles;
};
const html=fs.readFileSync('src/spatcat_mcp/ui/map.template.html','utf8');
assert.match(html,/#map \{ width: 100%; height: 540px;/);
assert.match(html,/<option value="usgs-topo" selected>/);
assert.doesNotMatch(html,/zoomAnimation: false/);
// Branding and hierarchy stay local; diagnostics and full attribution remain visible.
assert.match(html,/--usgs-navy: #00264c;/);
assert.match(html,/--usgs-blue: #005ea2;/);
assert.match(html,/<header class="brand-header" aria-label="U.S. Geological Survey">/);
assert.match(html,/<main>[\s\S]*<\/main>/);
assert.match(html,/#status, #basemap-status, #detail, \.map-note \{ font-size: \.8125rem;/);
assert.match(html,/#delivery, #basemap-diagnostics \{\s*font-size: \.75rem;/);
assert.match(html,/#basemap-credit \{[^}]*border-left: 3px solid var\(--usgs-blue\);[^}]*background: #f0f0f0;/);
assert.match(html,/#basemap-credit::before \{ content: "Basemap attribution · ";/);
assert.match(html,/#legend legend \{[^}]*font-size: 1\.125rem; font-weight: 700;/);
assert.match(html,/#legend label \{[^}]*min-height: 44px;[^}]*font-size: 1rem; font-weight: 600;/);
assert.match(html,/#layer-details \{[^}]*font-size: \.8125rem;/);
assert.match(html,/#layer-details h3 \{[^}]*font-size: \.875rem;/);
assert.match(html,/input:focus-visible \{\s*outline: 3px solid/);
assert.match(html,/@media \(max-width: 480px\)/);
assert.doesNotMatch(html,/<link|<img|@import|@font-face/);
assert.match(html,/#basemap-panel, #legend \{[^}]*border: 2px solid var\(--usgs-blue\);[^}]*background: #f4f8fb;/);
assert.match(html,/#basemap-panel legend, #legend legend \{/);
const body = html.split('<body>')[1].split('</main>')[0];
const orderedSections = ['basemap-panel', 'legend', 'basemap-credit', 'layer-details', 'diagnostics'];
for (let index = 1; index < orderedSections.length; index++) {
  assert(body.indexOf(`id="${orderedSections[index - 1]}"`) < body.indexOf(`id="${orderedSections[index]}"`));
}
assert.match(body,/<fieldset id="basemap-panel">[\s\S]*<label class="basemap-control" for="basemap">[\s\S]*id="basemap-status"[\s\S]*<\/fieldset>/);
assert.match(body,/<section id="diagnostics"[^>]*>[\s\S]*id="delivery"[\s\S]*id="basemap-diagnostics"[\s\S]*<\/section>/);
const source=html.split('<script>')[2].split('</script>')[0];
let timeout;
vm.runInNewContext(source,{window,document,L,TextEncoder,setTimeout:fn=>{timeout=fn;return 1;},clearTimeout:()=>{}});
assert.equal(sent[0].message.method,'ui/initialize');
const message=(data,origin='null',source=parent)=>listeners.message({data,origin,source});
message({jsonrpc:'2.0',id:'spatcat-init',result:{protocolVersion:'2026-01-26'}});
assert.equal(sent[1].message.method,'ui/notifications/initialized');
assert.equal(sent.at(-1).message.method,'ui/notifications/size-changed');
assert.equal(sent.at(-1).message.params.height,612);
assert.equal(sent.at(-1).message.params.width,800);
assert.equal(tileRequests,0); // no tiles before valid map payload
const payload={version:1,title:'<script>not executable</script>',roi:{west:0,east:1,south:0,north:1},layers:[{name:'Layer',layer_id:'a',status:'loaded',warnings:[],features:[{geometry:{type:'Polygon',coordinates:[[[0,0],[1,0],[1,1],[0,0]]]}}]}]};
const result={jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':payload}}};
message(result,'https://untrusted.example');
assert.equal(elements.features.children.length,0);
message(result,'null',{});
assert.equal(elements.features.children.length,0);
message(result);
assert.equal(elements.title.textContent,payload.title);
assert.equal(sent.at(-1).message.params.height,612);
assert.equal(received.features.length,1);
assert.equal(adds,1);
assert.equal(tileRequests,1); // first valid render enables default Topo
assert.match(tileUrl,/USGSTopo\/MapServer\/tile/);
assert.equal(elements['basemap-credit'].textContent,'Original Topo contributor credit');
mapEvents.zoomstart();mapEvents.zoomend();
assert.match(elements['basemap-diagnostics'].textContent,/zoomend:provider=usgs-topo/);
assert.match(elements['basemap-diagnostics'].textContent,/mapZoom=12/);
assert.doesNotMatch(elements['basemap-diagnostics'].textContent,/https:|coordinates|not executable/);
assert.equal(elements.legend.children[1].children[1].textContent,'Layer');
assert.equal(elements.legend.children[1].children[1].style.borderLeftColor,'#0072b2');
assert.equal(elements.legend.children[1].children[1].style.color,undefined);
assert.match(elements['layer-details'].children[1].textContent,/loaded; returned unknown, displayed 1/);
const civil={...payload,layers:[{...payload.layers[0],layer_id:'e4e0f051-bc9a-4755-806a-0c07946668e9',name:'USACE Civil Works District Boundary',warnings:['Attribution: USACE Pittsburgh District','Completeness unknown'],features_returned:1,features_omitted:0}]};
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':civil}}});
assert.equal(elements.legend.children[1].children[1].textContent,'USACE Civil Work District Boundary');
assert.match(elements['layer-details'].children[1].textContent,/returned 1, displayed 1, omitted 0/);
assert.match(elements['layer-details'].children[1].textContent,/Attribution: USACE Pittsburgh District/);
assert.match(elements['layer-details'].children[1].textContent,/Completeness unknown/);
for(const [layer_id,name] of [
  ['7782e817-9b82-4241-a608-305ac78a88e7','USACE Regulatory District Boundary'],
  ['d887b65d-7dff-4a8c-a40d-48257892e495','USACE Military District Boundary']
]) {
  const value={...civil,layers:[{...civil.layers[0],layer_id,name:'Provider supplied name'}]};
  message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':value}}});
  assert.equal(elements.legend.children[1].children[1].textContent,name);
  assert.match(elements['layer-details'].children[1].textContent,/Provider supplied name: loaded/);
  assert.match(elements['layer-details'].children[1].textContent,/Attribution: USACE Pittsburgh District/);
}
message(result);
assert.match(elements.delivery.textContent,/params.map=object/);
assert.doesNotMatch(elements.delivery.textContent,/not executable|coordinates|Layer/);
elements.in.onclick(); assert.equal(zooms,1);
elements.fit.onclick(); assert.equal(fits,6);
elements['layer-0'].checked=false; elements['layer-0'].listeners.change();
assert.equal(removed,5);
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{}});
assert.match(elements.status.textContent,/Map payload missing/);
assert.match(elements.delivery.textContent,/params._meta=absent/);
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{result:{_meta:{'spatcat/map':payload}},toolResult:{structuredContent:{private:'PRIVATE'}},content:[{text:'PRIVATE'}],private:'PRIVATE'}});
assert.match(elements.delivery.textContent,/result.map=object/);
assert.match(elements.delivery.textContent,/toolResult.structuredContent=object/);
assert.doesNotMatch(elements.delivery.textContent,/PRIVATE|coordinates/);
assert.match(elements.status.textContent,/Map payload missing/); // diagnostics never reroute real data
for (const params of [null,[],{_meta:null},{_meta:[],structuredContent:'PRIVATE'}]) {
  message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params});
  assert.match(elements.status.textContent,/Map payload missing/);
  assert.doesNotMatch(elements.delivery.textContent,/PRIVATE/);
}
const synthetic={...payload,synthetic:true};
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{structuredContent:{synthetic:true,synthetic_map:synthetic}}});
assert.match(elements.status.textContent,/Displaying 1 features/);
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{structuredContent:{synthetic:true,synthetic_map:payload}}});
assert.match(elements.status.textContent,/Map payload missing/);
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{structuredContent:{synthetic_map:synthetic}}});
assert.match(elements.status.textContent,/Map payload missing/);
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{structuredContent:payload}});
assert.match(elements.status.textContent,/Map payload missing/);
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{structuredContent:{synthetic:true,synthetic_map:{synthetic:true}}}});
assert.equal(elements.status.textContent,'Invalid map payload received from host.');
// An invalid metadata payload must not be silently replaced by the fallback.
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':{}},structuredContent:{synthetic:true,synthetic_map:synthetic}}});
assert.equal(elements.status.textContent,'Invalid map payload received from host.');
message(result);
assert.match(elements.status.textContent,/Displaying 1 features/);
const compat={geometry_delivery:'structured_compat',map_compat:{version:1,delivery:'structured_compat',map:payload}};
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{structuredContent:compat}});
assert.match(elements.status.textContent,/Displaying 1 features/);
for(const structuredContent of [
  {...compat,geometry_delivery:'metadata'},
  {...compat,map_compat:{...compat.map_compat,version:2}},
  {...compat,map_compat:{...compat.map_compat,delivery:'metadata'}},
  {...compat,map_compat:{...compat.map_compat,map:synthetic}},
  {map_compat:compat.map_compat},
]) {
  message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{structuredContent}});
  assert.match(elements.status.textContent,/Map payload missing/);
}
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':{}},structuredContent:compat}});
assert.equal(elements.status.textContent,'Invalid map payload received from host.');
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{structuredContent:{...compat,map_compat:{...compat.map_compat,map:{version:1}}}}});
assert.equal(elements.status.textContent,'Invalid map payload received from host.');
message(result);
assert.equal(tileRequests,1);
const boundaryRing=[[0,0],[1,0],[0,1],...Array(99996).fill([0,1]),[0,0]];
const boundaryPayload={...payload,layers:[{...payload.layers[0],features:[{geometry:{type:'Polygon',coordinates:[boundaryRing]}}]}]};
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':boundaryPayload}}});
assert.match(elements.status.textContent,/Displaying 1 features/);
boundaryRing.splice(3,0,[0,1]);
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':boundaryPayload}}});
assert.equal(elements.status.textContent,'Invalid map payload received from host.');
const ringPayload={...payload,layers:[{...payload.layers[0],features:[{geometry:{type:'MultiPolygon',coordinates:Array(500).fill([payload.layers[0].features[0].geometry.coordinates[0]])}}]}]};
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':ringPayload}}});
assert.match(elements.status.textContent,/Displaying 1 features/);
ringPayload.layers[0].features[0].geometry.coordinates.push([payload.layers[0].features[0].geometry.coordinates[0]]);
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':ringPayload}}});
assert.equal(elements.status.textContent,'Invalid map payload received from host.');
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':{...payload,title:'x'.repeat(5000000)}}}});
assert.equal(elements.status.textContent,'Invalid map payload received from host.');
message(result);
elements.basemap.value='https://untrusted.example'; elements.basemap.listeners.change();
assert.equal(tileRequests,1);
elements.basemap.value='usgs-topo'; elements.basemap.listeners.change();
assert.equal(tileRequests,2);
assert.equal(sent.at(-1).message.method,'ui/notifications/size-changed');
assert.equal(sent.at(-1).message.params.height,612);
assert.equal(tileUrl,'https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}');
assert.equal(tileOptions.maxNativeZoom,16);
assert.equal(tileOptions.updateWhenZooming,true);
assert.equal(tileOptions.referrerPolicy,'no-referrer');
assert.equal(elements['basemap-credit'].hidden,false);
assert.match(elements['basemap-status'].textContent,/Loading/);
tileHandlers.tileerror(); tileHandlers.load();
assert.match(elements['basemap-status'].textContent,/Some USGS Topo tiles failed/);
tileHandlers.loading(); tileHandlers.load();
assert.equal(elements['basemap-status'].textContent,'USGS Topo tiles loaded.');
const oldTopoHandlers={...tileHandlers};
tileHandlers.loading(); timeout();
assert.match(elements['basemap-status'].textContent,/timed out/);
assert.match(elements.status.textContent,/Displaying 1 features/);
elements.basemap.value='none'; elements.basemap.listeners.change();
assert.equal(elements['basemap-credit'].hidden,true);
const beforeImagery=tileRequests;
elements.basemap.value='usgs-imagery'; elements.basemap.listeners.change();
assert.equal(tileRequests,beforeImagery+1);
assert.equal(tileUrl,'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}');
assert.equal(tileOptions.minZoom,1);
assert.equal(tileOptions.updateWhenZooming,true);
assert.equal(tileOptions.maxNativeZoom,16);
assert.equal(tileOptions.referrerPolicy,'no-referrer');
assert.equal(elements['basemap-credit'].textContent,'USDA, USGS The National Map: Orthoimagery. Data refreshed June, 2024.v1.2');
oldTopoHandlers.tileerror();oldTopoHandlers.load();
assert.match(elements['basemap-status'].textContent,/Loading USGS Imagery/);
tileHandlers.tileerror();tileHandlers.load();
assert.match(elements['basemap-status'].textContent,/Some USGS Imagery tiles failed/);
tileHandlers.loading();tileHandlers.load();
assert.equal(elements['basemap-status'].textContent,'USGS Imagery tiles loaded.');
mapEvents.zoomend();
assert.match(elements['basemap-diagnostics'].textContent,/zoomend:provider=usgs-imagery,phase=loaded/);
for(let i=0;i<20;i++)mapEvents.moveend();
assert.equal(elements['basemap-diagnostics'].textContent.split(' | ').length,8);
tileHandlers.loading();timeout();
assert.match(elements['basemap-status'].textContent,/USGS Imagery timed out/);
elements.basemap.value='usgs-shaded-relief'; elements.basemap.listeners.change();
assert.equal(tileUrl,'https://basemap.nationalmap.gov/arcgis/rest/services/USGSShadedReliefOnly/MapServer/tile/{z}/{y}/{x}');
assert.equal(tileOptions.minZoom,1);
assert.equal(tileOptions.maxNativeZoom,16);
assert.equal(tileOptions.updateWhenZooming,true);
assert.equal(tileOptions.referrerPolicy,'no-referrer');
assert.equal(elements['basemap-credit'].textContent,'USGS The National Map: 3D Elevation Program. USGS Earth Resources Observation & Science (EROS) Center: GMTED2010. Data refreshed September, 2025.v1.1.');
tileHandlers.loading();tileHandlers.load();
assert.equal(elements['basemap-status'].textContent,'USGS Shaded Relief tiles loaded.');
mapEvents.zoomend();
assert.match(elements['basemap-diagnostics'].textContent,/provider=usgs-shaded-relief,phase=loaded/);
tileHandlers.tileerror();tileHandlers.load();
assert.match(elements['basemap-status'].textContent,/Some USGS Shaded Relief tiles failed/);
tileHandlers.loading();timeout();
assert.match(elements['basemap-status'].textContent,/USGS Shaded Relief timed out/);
elements.basemap.value='usgs-topo'; elements.basemap.listeners.change();
assert.equal(elements['basemap-credit'].textContent,'Original Topo contributor credit');
const office={...payload.layers[0],layer_id:'754f569e-f9ec-424c-8423-a4b4a97cec2c',features:[{geometry:{type:'Point',coordinates:[.5,.5]}}]};
const mixed={...payload,layers:[payload.layers[0],office]};
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':mixed}}});
assert.equal(circleMarkers,1);
assert.match(elements.status.textContent,/Displaying 2 features/);
assert.equal(elements.legend.children[2].children[1].textContent,'USACE District Offices');
for(const coordinates of [[181,0],[0,91],[0,0,0],[true,0]]){
  message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':{...payload,layers:[{...office,features:[{geometry:{type:'Point',coordinates}}]}]}}}});
  assert.equal(elements.status.textContent,'Invalid map payload received from host.');
}
for(const geometry of [
  {type:'LineString',coordinates:[[0,0],[1,1]]},
  {type:'MultiLineString',coordinates:[[[0,0],[1,1]],[[0,1],[1,0]]]},
]) {
  const nldi={...payload,layers:[{...payload.layers[0],layer_id:'nldi:USGS-05428500:upstream_flowlines',features:[{geometry}]}]};
  message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':nldi}}});
  assert.match(elements.status.textContent,/Displaying 1 features/);
  assert.deepEqual(received.features[0].geometry,geometry);
}
for(const geometry of [
  {type:'LineString',coordinates:[]},
  {type:'LineString',coordinates:[[0,0]]},
  {type:'LineString',coordinates:[[0,0],[0,0]]},
  {type:'LineString',coordinates:[[true,0],[1,1]]},
  {type:'LineString',coordinates:[[181,0],[1,1]]},
  {type:'MultiLineString',coordinates:[]},
  {type:'MultiLineString',coordinates:[[[0,0]]]},
]) {
  message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':{...payload,layers:[{...payload.layers[0],features:[{geometry}]}]}}}});
  assert.equal(elements.status.textContent,'Invalid map payload received from host.');
}
// Query overlay, feature identity, and safe popup text share the same result.
const popups=[];
const originalGeoJSON=L.geoJSON;
const originalRectangle=L.rectangle;
L.rectangle=()=>{const layer=originalRectangle();const add=layer.addTo;layer.addTo=()=>{add();return layer;};return layer;};
L.geoJSON=(data,options)=>{
  for(const feature of data.features){
    if(options.onEachFeature)options.onEachFeature(feature,{
      bindPopup:popup=>popups.push(popup.textContent),on:()=>{}
    });
  }
  const layer=originalGeoJSON(data,options);
  const add=layer.addTo;
  layer.addTo=()=>{add();return layer;};
  return layer;
};
const named={...payload,query_geometry:{type:'Point',coordinates:[.5,.5]},layers:[{
  ...payload.layers[0],features:[{...payload.layers[0].features[0],id:'17',properties:{label:'<img src=x> District'}}]
}]};
message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':named}}});
assert.match(popups[0],/<img src=x> District.*ID: 17/);
assert.match(popups[1],/Query geometry.*not the viewport/);
assert.equal(elements['layer-details'].children[2].children[0].textContent,'<img src=x> District (ID: 17)');
assert.match(elements.status.textContent,/Displaying 1 features/); // query isn't a match
const removedWithQuery=removed;
message(result);
assert.equal(removed,removedWithQuery+3); // match layer, viewport and query removed
for(const query_geometry of [
  {type:'Point',coordinates:[181,0]},
  {type:'LineString',coordinates:[[0,0],[1,1]]},
  {type:'Point',coordinates:[true,0]},
]) {
  message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':{...payload,query_geometry}}}});
  assert.equal(elements.status.textContent,'Invalid map payload received from host.');
}
for(const properties of [{label:{}},{label:'x'.repeat(161)}]) {
  message({jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{_meta:{'spatcat/map':{
    ...payload,layers:[{...payload.layers[0],features:[{...payload.layers[0].features[0],properties}]}]
  }}}});
  assert.equal(elements.status.textContent,'Invalid map payload received from host.');
}
message({jsonrpc:'2.0',method:'ui/resource-teardown',id:99});
assert.equal(sent.at(-1).message.id,99);
assert.equal(listeners.message,undefined);
assert.equal(destroyed,1);
assert.deepEqual(tileHandlers,{});
assert(lifecycleRemovals>=4,'Switches, timeouts and teardown must remove tile layers safely');
console.log('UI bridge, origin/source checks, safe text, rendering, controls and teardown: PASS');
