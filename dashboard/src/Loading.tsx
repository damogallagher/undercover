export function Loading({ failed }: Readonly<{ failed: boolean }>) {
  return failed ? (
    <p className="alert" role="alert">
      The backend is not responding.
    </p>
  ) : (
    <p>Loading</p>
  );
}
