import { useEffect, useState } from "react";
import { ApiError, getMyProfile, type PatientProfileOut } from "../../api/client";

export default function RegistrationTab() {
  const [profile, setProfile] = useState<PatientProfileOut | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getMyProfile()
      .then(setProfile)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load your profile."));
  }, []);

  return (
    <>
      <h2>Your Registration Details</h2>

      {error && <p role="alert">{error}</p>}

      {profile === null && <p>No profile on file yet.</p>}

      {profile && (
        <dl>
          <dt>Full name</dt>
          <dd>{profile.full_name}</dd>
          <dt>Date of birth</dt>
          <dd>{profile.date_of_birth}</dd>
          <dt>Phone</dt>
          <dd>{profile.contact_phone ?? "-"}</dd>
          <dt>Email</dt>
          <dd>{profile.contact_email ?? "-"}</dd>
        </dl>
      )}
    </>
  );
}
