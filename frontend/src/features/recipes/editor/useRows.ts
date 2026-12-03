import { useState } from 'react';

import type { Ingredient } from '../types';

interface Keyed {
  key: string;
}

export type IngredientRow = Ingredient & Keyed;
export type StepRow = { text: string } & Keyed;

export const newIngredient = (value?: Ingredient): IngredientRow => ({
  key: crypto.randomUUID(),
  name: '',
  quantity: '',
  unit: '',
  ...value,
});

export const newStep = (text = ''): StepRow => ({ key: crypto.randomUUID(), text });

/** An editable list. Stable keys keep text in the right box when a row is removed. */
export function useRows<T extends Keyed>(initial: () => T[], create: () => T) {
  const [items, setItems] = useState<T[]>(initial);

  return {
    items,
    add: () => setItems((current) => [...current, create()]),
    remove: (key: string) => setItems((current) => current.filter((item) => item.key !== key)),
    change: (key: string, patch: Partial<T>) =>
      setItems((current) =>
        current.map((item) => (item.key === key ? { ...item, ...patch } : item)),
      ),
  };
}

export type Rows<T extends Keyed> = ReturnType<typeof useRows<T>>;
