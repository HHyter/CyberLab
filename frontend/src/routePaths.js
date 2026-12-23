/** @param {string} pathname @param {Set<string>} allowedPaths */
export function resolveAppPath(pathname, allowedPaths) {
  const pathOnly = pathname.split(/[?#]/, 1)[0] || '';
  return isKnownAppPath(pathOnly, allowedPaths) ? pathOnly : '/dashboard';
}

/** @param {string} pathname @param {Set<string>} allowedPaths */
export function resolvePostLoginPath(pathname, allowedPaths) {
  const safePath = resolveAppPath(pathname, allowedPaths);
  return safePath === '/login' ? '/dashboard' : safePath;
}

/** @param {string} pathname @param {Set<string>} allowedPaths */
export function isKnownAppPath(pathname, allowedPaths) {
  return pathname === '/login'
    || allowedPaths.has(pathname)
    || /^\/(?:assets|vms)\/[1-9]\d*$/.test(pathname);
}
