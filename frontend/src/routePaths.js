/** @param {string} pathname @param {Set<string>} allowedPaths */
export function resolveAppPath(pathname, allowedPaths) {
  return pathname === '/login' || allowedPaths.has(pathname) ? pathname : '/dashboard';
}
