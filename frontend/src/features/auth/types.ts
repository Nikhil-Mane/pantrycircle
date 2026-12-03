export type Gender = 'female' | 'male' | 'non_binary' | 'other';

export const GENDERS: readonly Gender[] = ['female', 'male', 'non_binary', 'other'];

export interface PublicProfile {
  username: string;
  first_name: string;
  last_name: string;
  age: number;
  bio: string;
  avatar_url: string | null;
}

export interface OwnProfile extends PublicProfile {
  email: string;
  phone: string;
  gender: Gender | null;
  two_factor_enabled: boolean;
  is_admin: boolean;
  /** True when the last change is waiting for an administrator. */
  held_for_review: boolean;
}

export interface LoginResult {
  user: OwnProfile | null;
  two_factor_challenge_id: string | null;
}

export interface Registration {
  username: string;
  email: string;
  phone: string;
  password: string;
  first_name: string;
  last_name: string;
  age: number;
  bio: string;
}
