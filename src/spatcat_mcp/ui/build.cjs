// Produce a self-contained MCP HTML resource; no runtime CDN or asset routes.
const fs = require("node:fs");
const path = require("node:path");
const root = __dirname;
const leaflet = path.join(root, "node_modules/leaflet");
const read = name => fs.readFileSync(path.join(leaflet, name), "utf8");
if (JSON.parse(read("package.json")).version !== "1.9.4") throw new Error("Unexpected Leaflet version");
let js = read("dist/leaflet.js").replace(/\/\/# sourceMappingURL=.*$/gm, "");
js = js.replace(/<\/script/gi, "<\\/script");
let css = read("dist/leaflet.css").replace(/\r\n/g, "\n");
// Embed the package's small image assets so resource reads need no extra URLs.
css = css.replace(/url\(images\/([a-z0-9-]+\.png)\)/g, (_, name) => {
  const bytes = fs.readFileSync(path.join(leaflet, "dist/images", name));
  return `url(data:image/png;base64,${bytes.toString("base64")})`;
});
const html = fs.readFileSync(path.join(root, "map.template.html"), "utf8")
  .replace("/* LEAFLET_CSS */", () => css)
  .replace("/* LEAFLET_JS */", () => js);
const output = path.join(root, "map.html");
const notice = path.join(root, "LEAFLET-LICENSE.txt");
const license = read("LICENSE").replace(/\r\n/g, "\n");
if (process.argv.includes("--check")) {
  if (fs.readFileSync(output, "utf8") !== html || fs.readFileSync(notice, "utf8") !== license) {
    throw new Error("Map assets are stale: npm run build");
  }
  console.log("Bundled map HTML and Leaflet license are current");
} else {
  fs.writeFileSync(output, html);
  fs.writeFileSync(notice, license);
  console.log("Built self-contained Leaflet MCP App");
}
