// Preset dropdown values per asset category — required fields, no free text,
// per direction (dropdowns over NLP parsing: free, deterministic, zero API cost).
export const CATEGORIES = ['logo', 'emblem', 'tshirt', 'website'] as const
export type Category = (typeof CATEGORIES)[number]

export const CATEGORY_LABELS: Record<Category, string> = {
  logo: 'Logo',
  emblem: 'Emblem',
  tshirt: 'T-Shirt Design',
  website: 'Website',
}

const LOGO_MEDIUM_PRESETS = ['Paper cup', 'Business card', 'Letterhead', 'Packaging label', 'Storefront sign']
const LOGO_SIZE_PRESETS = ['50x50', '80x80', '100x100', '150x50']

export const MEDIUM_PRESETS: Record<Category, string[]> = {
  logo: LOGO_MEDIUM_PRESETS,
  emblem: LOGO_MEDIUM_PRESETS,
  tshirt: ['T-shirt front print', 'T-shirt back print', 'Hoodie print'],
  website: ['Landing page hero', 'Website banner', 'App screenshot'],
}

export const SIZE_PRESETS: Record<Category, string[]> = {
  logo: LOGO_SIZE_PRESETS,
  emblem: LOGO_SIZE_PRESETS,
  tshirt: ['200x250', '250x300', '300x400'],
  website: ['728x90', '1440x400', '320x100'],
}

export const FORMAT_PRESETS: string[] = ['Print (CMYK)', 'Digital (RGB)']

export const AUTHENTICITY_PREFERENCES = ['human_made', 'ai_assisted_ok', 'no_preference'] as const
export type AuthenticityPreference = (typeof AUTHENTICITY_PREFERENCES)[number]

export const AUTHENTICITY_LABELS: Record<AuthenticityPreference, string> = {
  human_made: 'Human-made',
  ai_assisted_ok: 'AI-assisted OK',
  no_preference: "Don't care",
}

export const DIMENSION_LABELS: Record<string, string> = {
  resolution: 'Resolution',
  color_mode: 'Color Mode',
  contrast: 'Contrast',
  legibility: 'Legibility',
  bleed: 'Bleed / Margin',
  creativity: 'Creativity',
  ai_generated: 'AI-Generated Likelihood',
}

// Roadmap stages persist through the whole process — status itself is never
// shown as separate text; it's implied by how far along this bar is.
export const ROADMAP_STAGES = ['Upload', 'Diagnose', 'Fiverr Match', 'Sent to Designer'] as const

export function roadmapProgress(status: string | undefined): { currentIndex: number; complete: boolean } {
  switch (status) {
    case 'flagged':
      return { currentIndex: 1, complete: false }
    case 'matched':
      return { currentIndex: 2, complete: false }
    case 'in_revision':
    case 'needs_revision':
    case 'pending_review':
      return { currentIndex: 3, complete: false }
    case 'delivered':
      return { currentIndex: 3, complete: true }
    case 'uploaded':
    default:
      return { currentIndex: 0, complete: false }
  }
}

// Statuses that mean "a designer still needs to act on this" — shared
// between the designer inbox (what to list) and the nav badge (how many).
export const AWAITING_REVISION_STATUSES = new Set(['matched', 'in_revision', 'needs_revision'])
