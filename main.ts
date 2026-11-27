import { copyFileSync, mkdirSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "entry.png");
const output = process.env.OUTPUT_DIR
  ? join(process.env.OUTPUT_DIR, "entry.png")
  : join(here, "output", "entry.png");

if (statSync(source).size > 1024 * 1024) {
  throw new Error("entry.png exceeds 1 MiB");
}

mkdirSync(dirname(output), { recursive: true });
copyFileSync(source, output);
console.log(output);
