import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = dirname(fileURLToPath(import.meta.url));
const outputDirectory = resolve(process.env.MAKEFUN_OUTPUT_DIR ?? "./out");

mkdirSync(outputDirectory, { recursive: true });
copyFileSync(join(root, "entry.png"), join(outputDirectory, "entry.png"));
