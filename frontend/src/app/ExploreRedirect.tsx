import { Navigate, useLocation } from 'react-router';

/** Search moved to the home page. Old links keep their filters. */
export function ExploreRedirect() {
  const { search } = useLocation();

  return <Navigate to={{ pathname: '/', search }} replace />;
}
