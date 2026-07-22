import { useState } from "react";
import AccountsTab from "./admin/AccountsTab";
import BookPatientTab from "./admin/BookPatientTab";

type TabId = "book-patient" | "accounts";

const TABS: { id: TabId; label: string }[] = [
  { id: "book-patient", label: "Book Patient" },
  { id: "accounts", label: "Accounts" },
];

export default function AdminDashboardPage() {
  const [activeTab, setActiveTab] = useState<TabId>("book-patient");

  return (
    <main>
      <h1>Admin Dashboard</h1>

      <div className="tablist" role="tablist" aria-label="Admin navigation">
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
        {activeTab === "book-patient" && <BookPatientTab />}
        {activeTab === "accounts" && <AccountsTab />}
      </div>
    </main>
  );
}
