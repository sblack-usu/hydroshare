import type { IRelation } from './types'

/** The relation labels HydroShare writes into `relation[].name` (`hs_core/models.py`, `Relation`). */
export const REPLACED_BY_LABEL = 'This resource has been replaced by a newer version'
export const VERSION_OF_LABEL = 'This resource updates and replaces a previous version'

// Only genuine same-origin pilot links may navigate as local versions.
export function parseResourceId(url: string | null | undefined): string | null {
  try {
    const target = new URL(url ?? '', location.origin)
    if (target.origin !== location.origin) return null
    return target.pathname.match(/^\/resource-v2\/([a-f0-9]{32})\/?$/)?.[1] ?? null
  } catch {
    return null
  }
}

/** A related resource: an internal link when its id is known, otherwise the original URL. */
export interface IVersionLink {
  url: string
  resourceId: string | null
}

export interface IVersionLinks {
  replacedBy: IVersionLink | null
  versionOf: IVersionLink | null
}

function toLink(url: string | null | undefined): IVersionLink {
  const value = (url ?? '').trim()
  return { url: value, resourceId: parseResourceId(value) }
}

function sameLabel(name: string | null | undefined, label: string): boolean {
  return (name ?? '').trim().toLowerCase() === label.toLowerCase()
}

/**
 * Finds the newer and older versions of a resource from its relations. A relation is matched by its
 * label, which is display text written by HydroShare.
 */
export function findVersionLinks(relations: IRelation[] | null | undefined): IVersionLinks {
  const find = (label: string): IVersionLink | null => {
    const relation = (relations ?? []).find(
      (item) => sameLabel(item.name, label) && (item.url ?? '').trim() !== '',
    )
    return relation ? toLink(relation.url) : null
  }
  return { replacedBy: find(REPLACED_BY_LABEL), versionOf: find(VERSION_OF_LABEL) }
}
