export function label(value: string): string {
  return value.replaceAll("_", " ").toLowerCase();
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Operation failed.";
}
