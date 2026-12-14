/* Development renderer test. All coordinates are fixed synthetic WGS84 data. */
"use strict";

const roiBounds = [[38.88, -77.06], [38.92, -77.02]];
const collection = {
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      properties: { name: "Synthetic polygon with hole", color: "#0072b2" },
      geometry: {
        type: "Polygon",
        coordinates: [
          [[-77.055, 38.885], [-77.04, 38.885], [-77.04, 38.91], [-77.055, 38.91], [-77.055, 38.885]],
          [[-77.05, 38.89], [-77.05, 38.90], [-77.045, 38.90], [-77.045, 38.89], [-77.05, 38.89]],
        ],
      },
    },
    {
      type: "Feature",
      properties: { name: "Synthetic multipart polygon", color: "#8844aa" },
      geometry: {
        type: "MultiPolygon",
        coordinates: [
          [[[-77.035, 38.885], [-77.025, 38.885], [-77.025, 38.895], [-77.035, 38.895], [-77.035, 38.885]]],
          [[[-77.035, 38.905], [-77.025, 38.905], [-77.025, 38.915], [-77.035, 38.915], [-77.035, 38.905]]],
        ],
      },
    },
  ],
};

function initialize() {
  const status = document.getElementById("status");
  if (typeof L === "undefined") {
    status.textContent = "Leaflet unavailable. Run npm ci --ignore-scripts in tests/leaflet-demo, then reload.";
    return;
  }
  const map = L.map("map", { zoomControl: true });
  // Initialize center/zoom before Leaflet attaches its vector renderer.
  map.fitBounds(roiBounds);
  const polygons = L.geoJSON(collection, {
    style: feature => ({ color: feature.properties.color, weight: 2, fillOpacity: 0.3, fillRule: "evenodd" }),
    onEachFeature: (feature, layer) => {
      // DOM text nodes avoid interpreting upstream strings as popup HTML.
      const popup = document.createElement("span");
      popup.textContent = feature.properties.name;
      layer.bindPopup(popup);
      layer.on("click", () => {
        document.getElementById("details").textContent = `${feature.properties.name}: ${feature.geometry.type}. Synthetic, not catalog data.`;
      });
    },
  }).addTo(map);
  L.rectangle(roiBounds, { color: "#333", weight: 2, dashArray: "6 4", fill: false, interactive: false }).addTo(map);
  document.getElementById("fit").addEventListener("click", () => map.fitBounds(roiBounds));
  document.getElementById("visible").addEventListener("change", event => {
    if (event.target.checked) polygons.addTo(map);
    else map.removeLayer(polygons);
  });
  status.textContent = `Leaflet ${L.version}: 2 synthetic features loaded (3 polygon pieces, including a hole). Visual confirmation required.`;
}

initialize();
