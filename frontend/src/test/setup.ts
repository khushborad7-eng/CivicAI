import "@testing-library/jest-dom";

const store: Record<string, string> = {};
const mockStorage = {
  getItem: (key: string) => (key in store ? store[key] : null),
  setItem: (key: string, val: string) => {
    store[key] = String(val);
  },
  removeItem: (key: string) => {
    delete store[key];
  },
  clear: () => {
    Object.keys(store).forEach((k) => delete store[k]);
  },
};

Object.defineProperty(globalThis, "localStorage", { value: mockStorage, writable: true });
Object.defineProperty(window, "localStorage", { value: mockStorage, writable: true });
