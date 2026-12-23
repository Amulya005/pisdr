// CI server lifetime is controlled by scripts/ci_dashboard.py.
export function syntheticUrl(value: string | undefined): string | undefined {
  if (value && !/^http:\/\/127\.0\.0\.1:\d+$/.test(value)) {
    throw Error("Synthetic browser tests require a loopback fixture");
  }
  return value;
}
