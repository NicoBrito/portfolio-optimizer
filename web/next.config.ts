import type { NextConfig } from "next";

const config: NextConfig = {
  // GitHub Pages only serves static files, under the name of the repository.
  output: "export",
  basePath: "/portfolio-optimizer",
};

export default config;
