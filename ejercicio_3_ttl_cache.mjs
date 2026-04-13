/**
 * Ejercicio 3 — TTLCache (evicción: expira antes, no LRU).
 * getOrFetch: una sola fetch por clave concurrente (thundering herd).
 */
export class TTLCache {
  /** @param {{ maxSize: number }} opts */
  constructor(opts) {
    if (!(opts.maxSize >= 1)) {
      throw new RangeError('maxSize must be >= 1');
    }
    this.maxSize = opts.maxSize;
    /** @type {Map<string, { value: unknown, expiresAt: number }>} */
    this._data = new Map();
    /** Min-heap por expiresAt; entradas obsoletas se ignoran al extraer */
    this._heap = [];
    /** @type {Map<string, Promise<unknown>>} */
    this._inFlight = new Map();
  }

  _parent(i) {
    return (i - 1) >> 1;
  }
  _swap(i, j) {
    [this._heap[i], this._heap[j]] = [this._heap[j], this._heap[i]];
  }
  _siftUp(i) {
    while (i > 0 && this._heap[i].expiresAt < this._heap[this._parent(i)].expiresAt) {
      const p = this._parent(i);
      this._swap(i, p);
      i = p;
    }
  }
  _siftDown(i) {
    const n = this._heap.length;
    for (;;) {
      let m = i;
      const l = i * 2 + 1,
        r = l + 1;
      if (l < n && this._heap[l].expiresAt < this._heap[m].expiresAt) m = l;
      if (r < n && this._heap[r].expiresAt < this._heap[m].expiresAt) m = r;
      if (m === i) break;
      this._swap(i, m);
      i = m;
    }
  }
  _heapPush(entry) {
    this._heap.push(entry);
    this._siftUp(this._heap.length - 1);
  }
  _heapPopMin() {
    const h = this._heap;
    if (!h.length) return null;
    this._swap(0, h.length - 1);
    const min = h.pop();
    if (h.length) this._siftDown(0);
    return min;
  }

  _pruneExpired() {
    const now = Date.now();
    while (this._heap.length) {
      const top = this._heap[0];
      const cur = this._data.get(top.key);
      if (!cur || cur.expiresAt !== top.expiresAt || cur.expiresAt <= now) {
        this._heapPopMin();
        if (cur && cur.expiresAt <= now) this._data.delete(top.key);
        continue;
      }
      break;
    }
  }

  /** Expulsa una entrada válida con expiresAt mínimo (entre las que ya estaban). */
  _evictSoonestValidEntry() {
    this._pruneExpired();
    for (;;) {
      const min = this._heapPopMin();
      if (!min) return;
      const cur = this._data.get(min.key);
      if (cur && cur.expiresAt === min.expiresAt) {
        this._data.delete(min.key);
        return;
      }
    }
  }

  get(key) {
    const e = this._data.get(key);
    if (!e) return null;
    if (e.expiresAt <= Date.now()) {
      this._data.delete(key);
      return null;
    }
    return e.value;
  }

  set(key, value, ttl) {
    const expiresAt = Date.now() + ttl;
    if (this._data.has(key)) {
      this._data.set(key, { value, expiresAt });
      this._heapPush({ key, expiresAt });
      this._pruneExpired();
      return;
    }
    this._pruneExpired();
    while (this._data.size >= this.maxSize) {
      this._evictSoonestValidEntry();
    }
    this._data.set(key, { value, expiresAt });
    this._heapPush({ key, expiresAt });
  }

  delete(key) {
    this._data.delete(key);
  }

  /**
   * @template T
   * @param {string} key
   * @param {() => Promise<T>} fetchFn
   * @param {number} ttl
   * @returns {Promise<T>}
   */
  async getOrFetch(key, fetchFn, ttl) {
    const hit = this.get(key);
    if (hit !== null) return /** @type {T} */ (hit);

    let p = this._inFlight.get(key);
    if (p) return /** @type {Promise<T>} */ (p);

    p = (async () => {
      try {
        const v = await fetchFn();
        this.set(key, v, ttl);
        return v;
      } finally {
        this._inFlight.delete(key);
      }
    })();

    this._inFlight.set(key, p);
    return /** @type {Promise<T>} */ (p);
  }
}
