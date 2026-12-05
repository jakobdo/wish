const reserved = new Set(['api', 'assets', 'icons'])

function slugify(name) {
  return name.toLowerCase()
    .replaceAll('æ', 'ae').replaceAll('ø', 'oe').replaceAll('å', 'aa')
    .normalize('NFKD').replace(/\p{Mark}/gu, '')
    .replace(/[^\p{Letter}\p{Number}]+/gu, '-')
    .replace(/^-|-$/g, '') || 'person'
}

export function personPaths(people) {
  const bases = new Set(people.map(person => slugify(person.name)))
  const used = new Set(reserved)
  return new Map(people.map(({ id, name }) => {
    const base = slugify(name)
    let slug = base
    if (used.has(slug)) {
      let suffix = id
      do {
        slug = base + '-' + suffix++
      } while (used.has(slug) || bases.has(slug))
    }
    used.add(slug)
    return [id, '/' + encodeURIComponent(slug)]
  }))
}

export function personFromUrl(url, paths) {
  const path = url.pathname.replace(/\/$/, '') || '/'
  const legacyId = path === '/' ? url.searchParams.get('person') : null
  for (const [id, personPath] of paths) {
    if (path === personPath || legacyId === String(id)) return id
  }
  return null
}
