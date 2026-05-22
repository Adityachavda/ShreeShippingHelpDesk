export const ADMIN_ROLES = ['IT Admin'];
export const IT_ROLES = ['IT Admin', 'IT Team'];

export function hasRole(user, roles) {
  const roleSet = new Set([user?.role, ...(user?.roles || [])].filter(Boolean));
  return roles.some((role) => roleSet.has(role));
}
