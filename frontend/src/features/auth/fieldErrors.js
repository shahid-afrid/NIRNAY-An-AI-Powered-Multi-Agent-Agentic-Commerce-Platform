// Turns the backend's validation details into { fieldName: message }.
export function fieldErrorsFrom(error) {
  const details = error?.details?.details
  if (!Array.isArray(details)) return {}
  return Object.fromEntries(details.map((d) => [d.field, d.message.replace(/^Value error, /, '')]))
}
