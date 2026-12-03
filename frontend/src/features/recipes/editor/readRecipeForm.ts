import { formValue } from '../../../components/form/formValue';
import type { Course, Cuisine, RecipeKind } from '../types';

export function readRecipeForm(form: FormData) {
  const number = (name: string) => Number(formValue(form, name));
  // An empty box means "not known", which is different from zero.
  const optionalNumber = (name: string) => (formValue(form, name) ? number(name) : null);

  return {
    kind: formValue(form, 'kind') as RecipeKind,
    title: formValue(form, 'title'),
    description: formValue(form, 'description'),
    cuisine: formValue(form, 'cuisine') as Cuisine,
    course: formValue(form, 'course') as Course,
    total_minutes: number('total_minutes'),
    servings: number('servings'),
    difficulty: number('difficulty'),
    calories: optionalNumber('calories'),
    protein_grams: optionalNumber('protein_grams'),
    cost_amount: optionalNumber('cost_amount'),
  };
}
