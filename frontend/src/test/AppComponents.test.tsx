import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { PriorityBadge, StatCard, StatusBadge } from "@/components/common/BadgesAndStats";
import { DuplicateWarning } from "@/components/issues/VerificationAndDuplicates";
import { AIAnalysisCard } from "@/components/ai/AIAnalysisCard";
import { LeaderboardTable, RewardCard } from "@/components/gamification/GamificationWidgets";
import { LoginPage } from "@/pages/public/AuthPages";
import { AuthProvider } from "@/contexts/AuthContext";
import { AlertCircle } from "lucide-react";

function renderWithProviders(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe("CivicAI Frontend Components", () => {
  it("renders StatCard, PriorityBadge, and StatusBadge", () => {
    render(
      <div>
        <StatCard title="Verified Reports" value={42} icon={AlertCircle} />
        <PriorityBadge priority="CRITICAL" />
        <StatusBadge status="COMMUNITY_VERIFICATION" />
      </div>
    );
    expect(screen.getByText("Verified Reports")).toBeInTheDocument();
    expect(screen.getByText("42")).toBeInTheDocument();
    expect(screen.getByText("CRITICAL")).toBeInTheDocument();
    expect(screen.getByText("COMMUNITY VERIFICATION")).toBeInTheDocument();
  });

  it("renders DuplicateWarning with matching issue links", () => {
    render(
      <MemoryRouter>
        <DuplicateWarning
          matches={[
            {
              issue_id: "123",
              reference_code: "CIV-2612-A101",
              title: "Pothole at Six Roads",
              status: "ASSIGNED",
              category_name: "Road Damage",
              overall_score: 0.86,
              text_similarity: 0.8,
              category_similarity: 1,
              geo_distance_meters: 45,
              time_diff_hours: 4,
              reason: "within 45m, same category",
            },
          ]}
        />
      </MemoryRouter>
    );
    expect(screen.getByText(/Possible Nearby Similar Reports Found/i)).toBeInTheDocument();
    expect(screen.getByText("CIV-2612-A101")).toBeInTheDocument();
    expect(screen.getByText(/86% similarity/i)).toBeInTheDocument();
  });

  it("renders AIAnalysisCard with demo notice and uncertainty disclaimer", () => {
    render(
      <AIAnalysisCard
        aiSummary="Large pothole near entrance"
        aiSuggestedCategory="Road Damage"
        keywords={["pothole", "entrance"]}
        aiResults={[{ analysis_type: "image_cv", is_demo_fallback: true, summary: "Demo mode" }]}
        mlPredictions={[
          { prediction_type: "priority", predicted_label: "HIGH", confidence: 0.84 },
          {
            prediction_type: "resolution_time",
            predicted_value: 48,
            uncertainty_range: "36-60 hours",
            disclaimer: "Estimated from historical patterns; not an official SLA deadline.",
          },
        ]}
      />
    );
    expect(screen.getByText("CV Demo Mode")).toBeInTheDocument();
    expect(screen.getByText("Road Damage")).toBeInTheDocument();
    expect(screen.getByText(/not an official SLA deadline/i)).toBeInTheDocument();
  });

  it("renders RewardCard and LeaderboardTable", () => {
    render(
      <div>
        <RewardCard points={275} level="Community Hero" nextLevel="Civic Champion" pointsToNext={225} />
        <LeaderboardTable
          entries={[
            { rank: 1, user_id: "u1", username: "aarav", full_name: "Aarav Patel", ward_area: "Navrangpura", level: "Community Hero", points: 275 },
          ]}
        />
      </div>
    );
    expect(screen.getByText("275 pts")).toBeInTheDocument();
    expect(screen.getByText("Aarav Patel")).toBeInTheDocument();
  });

  it("allows filling demo credentials on LoginPage", () => {
    renderWithProviders(<LoginPage />);
    const demoBtn = screen.getByRole("button", { name: /Citizen \(Aarav\)/i });
    fireEvent.click(demoBtn);
    const emailInput = screen.getByPlaceholderText("citizen@civicai.org") as HTMLInputElement;
    expect(emailInput.value).toBe("citizen@civicai.org");
  });
});
