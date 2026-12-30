export interface ISpatialGeo {
  '@type'?: string
  box?: string
  latitude?: number | string
  longitude?: number | string
  [key: string]: unknown
}

export interface IOrganization {
  name?: string | null
  url?: string | null
  address?: string | null
}

export interface IPersonIdentifier {
  propertyID?: string
  value?: string
  url?: string
}

/** An author. Authors can be a person or an organization. */
export interface ICreator {
  '@type'?: string
  name?: string | null
  email?: string | null
  url?: string | null
  address?: string | null
  affiliation?: IOrganization | null
  identifier?: IPersonIdentifier[] | null
}

/**
 * A link to another resource or a web page. `relation` entries also carry the relation type in
 * `name` (for example "This resource has been replaced by a newer version"), and the citation or
 * title of the related item in `description`.
 */
export interface IRelation {
  name?: string | null
  description?: string | null
  url?: string | null
}

export interface IResourceMetadata {
  name?: string
  creator?: ICreator[] | null
  citation?: string[] | string | null
  datePublished?: string | null
}
