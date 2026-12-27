import { useCallback, useEffect, useRef, useState } from 'react';

export function useLoad(fn, deps) {
  const [state, set] = useState({ data: null, error: '', loading: true });
  const seq = useRef(0);
  const run = useCallback(async (...args) => {
    const id = ++seq.current; // ignore answers that arrive late for an earlier farm
    set((s) => ({ ...s, loading: true, error: '' }));
    try {
      const data = await fn(...args);
      if (id === seq.current) set({ data, error: '', loading: false });
    } catch (e) {
      if (id === seq.current) set((s) => ({ ...s, error: e.message, loading: false }));
    }
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { run(); }, [run]);
  return { ...state, reload: run };
}
