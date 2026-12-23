// Generate from installed, locked packages. No registry access or developer paths.
import { readFileSync, writeFileSync } from "node:fs";
import { strict as assert } from "node:assert";

const read = (path) => readFileSync(path, "utf8").replace(/\r\n/g, "\n").trim();
const { packages } = JSON.parse(read("package-lock.json"));
const components = {
  react: "React including the JSX runtime",
  "react-dom": "React DOM",
  scheduler: "React Scheduler",
  "lucide-react": "Lucide React icons including portions derived from Feather",
  "@fontsource-variable/inter":
    "Inter variable font and Fontsource stylesheets",
  vite: "Vite browser runtime helper",
};
const runtime = Object.keys(packages).filter(
  (k) => k.startsWith("node_modules/") && !packages[k].dev,
);
assert.deepEqual(
  runtime.sort(),
  Object.keys(components)
    .filter((k) => k !== "vite")
    .map((k) => "node_modules/" + k)
    .sort(),
  "Review newly added runtime packages before regenerating notices",
);
const sections = [
  "PISDR | Third-party notices\n\nThe frontend redistributes the following components under their respective terms. These notices do not license PISDR itself or any research dataset.",
];
sections.push([
  "Research data sources and transformations",
  "Fabian Constante, Fernando Silva and António Pereira (2019), DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS, v5.",
  "https://doi.org/10.17632/8gx2fvg2k6.5 | https://creativecommons.org/licenses/by/4.0/",
  "DataCo records were cleaned, grouped and modeled. The dashboard reports aggregate metrics and simulated comparisons.",
  "Olist, Brazilian E-Commerce Public Dataset by Olist. Noncommercial reference to an aggregate timing analysis.",
  "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce | https://creativecommons.org/licenses/by-nc-sa/4.0/",
  "No source records are distributed. Demonstration shipments are synthetic. No endorsement implied.",
].join("\n"));
for (const [name, title] of Object.entries(components)) {
  const dir = "node_modules/" + name;
  const pkg = JSON.parse(read(dir + "/package.json"));
  assert.equal(pkg.version, packages[dir].version);
  let license = read(dir + (name === "vite" ? "/LICENSE.md" : "/LICENSE"));
  if (name === "vite") {
    // Only the core helper enters the browser, not the build tool's server dependencies.
    assert(license.includes("# Licenses of bundled dependencies"));
    license = license.split("# Licenses of bundled dependencies")[0].trim();
  }
  assert(license.includes("Copyright"));
  sections.push(
    [
      title,
      name + " " + pkg.version + " | " + pkg.license,
      "https://www.npmjs.com/package/" + name + "/v/" + pkg.version,
      "",
      license,
    ].join("\n"),
  );
}
const text = sections.join("\n\n" + "=".repeat(72) + "\n\n") + "\n";
const target = "public/THIRD_PARTY_NOTICES.txt";
if (process.argv.includes("--write")) writeFileSync(target, text);
else
  assert(
    read(target) === text.trim(),
    "Third-party notices changed. Review and regenerate with npm run notices:write.",
  );
console.log(
  "Verified " + Object.keys(components).length + " third-party notices",
);
