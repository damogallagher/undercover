export function Loading({ failed }: Readonly<{ failed: boolean }>) {
  return failed ? (
    <p className="alert" role="alert">
      Could not load this. Check that the backend is running.
    </p>
  ) : (
    <p>Loading</p>
  );
}
