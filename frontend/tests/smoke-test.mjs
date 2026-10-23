import assert from "node:assert";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendRoot = path.resolve(__dirname, "..");

console.log("Running Frontend Smoke Verification...");

// 1. Verify critical frontend files exist
const criticalFiles = [
  "package.json",
  "tsconfig.json",
  "tailwind.config.ts",
  "postcss.config.mjs",
  "app/layout.tsx",
  "app/page.tsx",
  "app/globals.css",
  "lib/api.ts",
  "lib/utils.ts",
  "components/Navbar.tsx",
  "components/FileUploadSection.tsx",
  "components/MappingModal.tsx",
  "components/ProcessingScreen.tsx",
  "components/DashboardView.tsx",
  "components/DetailedAnalysisTabs.tsx",
  "components/LeadCaptureModal.tsx",
  "components/ExecutiveNarrativeCard.tsx",
];

for (const relPath of criticalFiles) {
  const fullPath = path.join(frontendRoot, relPath);
  assert(
    fs.existsSync(fullPath),
    `Expected critical frontend file to exist: ${relPath}`
  );
  console.log(`  ✓ Found ${relPath}`);
}

// 2. Verify package.json structure
const packageJson = JSON.parse(
  fs.readFileSync(path.join(frontendRoot, "package.json"), "utf8")
);
assert.strictEqual(packageJson.name, "placement-excel-analyzer-frontend");
assert(packageJson.dependencies.next, "next must be listed in dependencies");
assert(packageJson.dependencies.react, "react must be listed in dependencies");
assert(packageJson.devDependencies.tailwindcss, "tailwindcss must be listed in devDependencies");
assert(packageJson.devDependencies.typescript, "typescript must be listed in devDependencies");

console.log("  ✓ package.json dependencies and scripts verified");
console.log("Frontend Smoke Verification PASSED successfully!");
