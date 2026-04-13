/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

declare module "@ttl" {
  export class TTLCache {
    constructor(opts: { maxSize: number });
    get(key: string): unknown;
    set(key: string, value: unknown, ttl: number): void;
    getOrFetch<T>(key: string, fetchFn: () => Promise<T>, ttl: number): Promise<T>;
  }
}
