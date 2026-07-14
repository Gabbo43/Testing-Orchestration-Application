import { useState } from "react";
import AppointmentsTab from "./doctor/AppointmentsTab";
import HomeTab from "./doctor/HomeTab";
import PatientsTab from "./doctor/PatientsTab";
import PrescriptionsTab from "./doctor/PrescriptionsTab";

type TabId = "home" | "appointments" | "prescriptions" | "patients";

const TABS: { id: TabId; label: string }[] = [
  { id: "home", label: "Home" },
  { id: "appointments", label: "Appointments" },
  { id: "prescriptions", label: "Prescriptions" },
  { id: "patients", label: "Patients" },
];

export default function DoctorDashboardPage() {
  const [activeTab, setActiveTab] = useState<TabId>("home");

  return (
    <main>
      <h1>Doctor Dashboard</h1>

      <div className="tablist" role="tablist" aria-label="Doctor navigation">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.id}
            className={activeTab === tab.id ? "tab tab-active" : "tab"}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div role="tabpanel">
        {activeTab === "home" && <HomeTab />}
        {activeTab === "appointments" && <AppointmentsTab />}
        {activeTab === "prescriptions" && <PrescriptionsTab />}
        {activeTab === "patients" && <PatientsTab />}
      </div>
    </main>
  );
}
