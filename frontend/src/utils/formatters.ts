/**
 * Format currency amount into Indian Rupee (₹) format
 */
export function formatRupees(amount: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount);
}

/**
 * Format quantity with appropriate unit
 */
export function formatQuantity(quantity: number, unit: string = 'Quintals'): string {
  return `${quantity.toLocaleString('en-IN')} ${unit}`;
}

/**
 * Format ISO or standard date string for farmer display
 */
export function formatDate(dateString: string): string {
  if (!dateString) return '—';
  try {
    const d = new Date(dateString);
    return d.toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    });
  } catch {
    return dateString;
  }
}

