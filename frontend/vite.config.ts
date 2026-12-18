import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";

export default defineConfig({
  plugins: [
    react(),
    {
      name: "warmreach-shell",
      apply: "build",
      writeBundle(_, bundle) {
        const urls = [
          "/",
          "/mark.svg",
          "/manifest.webmanifest",
          ...Object.keys(bundle).map((file) => "/" + file),
        ];
        const source = readFileSync("worker.js", "utf8");
        const version = createHash("sha256")
          .update(JSON.stringify(urls))
          .update(source)
          .digest("hex")
          .slice(0, 16);
        writeFileSync(
          "dist/sw.js",
          "const shell=" +
            JSON.stringify(urls) +
            ', version="warmreach-' +
            version +
            '";\n' +
            source,
        );
      },
    },
  ],
});
