export const RECIPE_KINDS = ['veg', 'non_veg', 'egg', 'seafood'] as const;
export const DIETS = ['any', 'vegetarian', 'eggetarian', 'pescetarian', 'vegan', 'jain'] as const;
export const DIET_TAGS = ['vegan', 'jain'] as const;
export const CUISINES = [
  'indian',
  'pan_asian',
  'chinese',
  'english',
  'italian',
  'mexican',
  'mediterranean',
  'other',
] as const;
export const COURSES = [
  'breakfast',
  'appetizer',
  'soup',
  'salad',
  'main',
  'bread',
  'snack',
  'dessert',
  'beverage',
] as const;
export const SORTS = ['recommended', 'top_rated', 'trending', 'most_viewed', 'newest'] as const;
/** Half-star steps from 0.5 to 5. */
export const STAR_VALUES = Array.from({ length: 10 }, (_, index) => (index + 1) / 2);

export type RecipeKind = (typeof RECIPE_KINDS)[number];
export type Diet = (typeof DIETS)[number];
export type DietTag = (typeof DIET_TAGS)[number];
export type Cuisine = (typeof CUISINES)[number];
export type Course = (typeof COURSES)[number];

export interface Creator {
  username: string;
  first_name: string;
  last_name: string;
  avatar_url: string | null;
}

export interface RecipeCardData {
  id: string;
  title: string;
  creator: Creator;
  diet: { kind: RecipeKind; is_veg: boolean };
  tags: string[];
  cuisine: Cuisine;
  course: Course;
  total_minutes: number;
  speed: number;
  difficulty: number;
  cost_amount: number | null;
  cost_currency: string;
  calories: number | null;
  protein_grams: number | null;
  servings: number;
  view_count: number;
  rating_average: number | null;
  rating_count: number;
  comment_count: number;
  cover_url: string | null;
  status: 'published' | 'pending' | 'blocked';
  ingredient_preview: string[];
  created_at: string;
}

export interface Ingredient {
  name: string;
  quantity: string;
  unit: string;
}

export interface RecipeMedia {
  id: string;
  kind: 'image' | 'video';
  url: string;
  review_status: 'approved' | 'pending';
}

export interface RecipeDetail extends RecipeCardData {
  description: string;
  steps: string[];
  ingredients: Ingredient[];
  equipment: string[];
  media: RecipeMedia[];
  version: number;
  is_owner: boolean;
}

export interface RecipeInput {
  kind: RecipeKind;
  title: string;
  description: string;
  cuisine: Cuisine;
  course: Course;
  total_minutes: number;
  servings: number;
  difficulty: number;
  calories: number | null;
  protein_grams: number | null;
  cost_amount: number | null;
  ingredients: Ingredient[];
  equipment: string[];
  steps: string[];
  diet_tags: DietTag[];
  tags: string[];
}

export interface SearchPage {
  items: RecipeCardData[];
  next_cursor: string | null;
}
