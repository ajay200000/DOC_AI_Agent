import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, "..", "");
  const apiHost = env.API_HOST ?? "127.0.0.1";
  const apiPort = env.API_PORT ?? "8000";

  return {
    envDir: "..",
    plugins: [react()],
    server: {
      host: env.VITE_HOST ?? "127.0.0.1",
      port: Number(env.VITE_PORT ?? "5173"),
      proxy: {
        "/api": `http://${apiHost}:${apiPort}`,
      },
    },
  };
});
