import { useState } from "react";
import BookingTab from "./patient/BookingTab";
import DashboardTab from "./patient/DashboardTab";
import PrescriptionsTab from "./patient/PrescriptionsTab";
import RegistrationTab from "./patient/RegistrationTab";

type TabId = "dashboard" | "registration" | "booking" | "prescriptions";

const TABS: { id: TabId; label: string }[] = [
  { id: "dashboard", label: "Dashboard" },
  { id: "registration", label: "Registration" },
  { id: "booking", label: "Booking" },
  { id: "prescriptions", label: "Prescriptions" },
];

export default function PatientDashboardPage() {
  const [activeTab, setActiveTab] = useState<TabId>("dashboard");

  return (
    <main>
      <h1>Patient Dashboard</h1>

      <div className="tablist" role="tablist" aria-label="Patient navigation">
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
        {activeTab === "dashboard" && <DashboardTab />}
        {activeTab === "registration" && <RegistrationTab />}
        {activeTab === "booking" && <BookingTab />}
        {activeTab === "prescriptions" && <PrescriptionsTab />}
      </div>
    </main>
  );
}
