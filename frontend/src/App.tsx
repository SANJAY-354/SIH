import React, { useState, useEffect } from "react";
import { Header } from "./components/Header";
import { Sidebar } from "./components/Sidebar";
import { Stepper } from "./components/Stepper";
import { BusinessProfilePage } from "./pages/BusinessProfilePage";
import { ApprovalIntelPage } from "./pages/ApprovalIntelPage";
import { ChecklistPage } from "./pages/ChecklistPage";
import { DocValidationPage } from "./pages/DocValidationPage";
import { SLATrackingPage } from "./pages/SLATrackingPage";
import { RenewalsPage } from "./pages/RenewalsPage";
import {
  createOrGetBusiness,
  submitBusinessProfile,
  identifyApprovals,
  generateChecklist,
  getChecklist,
  type ApprovalIdentificationResult,
  type ChecklistResponse,
  type ChecklistItemResponse,
  type ApplicationResponse,
} from "./api/client";

export const App: React.FC = () => {
  const [activePage, setActivePage] = useState<string>("profile");
  const [businessId, setBusinessId] = useState<string>("");
  const [approvalsData, setApprovalsData] = useState<ApprovalIdentificationResult | null>(null);
  const [checklistData, setChecklistData] = useState<ChecklistResponse | null>(null);
  const [selectedChecklistItem, setSelectedChecklistItem] = useState<ChecklistItemResponse | null>(null);
  const [applicationData, setApplicationData] = useState<ApplicationResponse | null>(null);

  const [profileContext, setProfileContext] = useState<{
    industry: string;
    locationState: string;
    projectSize: string;
    investment: string;
    businessActivity: string;
    hazardousMaterials: boolean;
    operationalStage: string;
  }>({
    industry: "chemical",
    locationState: "Tamil Nadu",
    projectSize: "large",
    investment: "50000000",
    businessActivity: "Active pharmaceutical intermediate synthesis and bulk chemicals manufacturing",
    hazardousMaterials: true,
    operationalStage: "pre-construction",
  });

  const [isLoadingApprovals, setIsLoadingApprovals] = useState<boolean>(false);
  const [isLoadingChecklist, setIsLoadingChecklist] = useState<boolean>(false);
  const [approvalError, setApprovalError] = useState<string | null>(null);
  const [checklistError, setChecklistError] = useState<string | null>(null);

  // Map activePage to 6-stage lifecycle stepper
  const currentStep =
    activePage === "profile"
      ? 1
      : activePage === "approvals"
      ? 2
      : activePage === "checklist"
      ? 3
      : activePage === "documents"
      ? 4
      : activePage === "sla"
      ? 5
      : activePage === "renewals"
      ? 6
      : 1;

  // Pre-initialize default business, approvals & checklist on mount
  useEffect(() => {
    const initialize = async () => {
      setIsLoadingApprovals(true);
      try {
        const business = await createOrGetBusiness({
          name: "Coromandel Advanced Organics Ltd",
          legal_name: "Coromandel Advanced Organics Private Limited",
          contact_email: "compliance@coromandel-organics.in",
        });
        setBusinessId(business.id);

        const profile = await submitBusinessProfile({
          business_id: business.id,
          industry: profileContext.industry,
          location_state: profileContext.locationState,
          project_size: profileContext.projectSize,
          investment: Number(profileContext.investment),
          business_activity: profileContext.businessActivity,
          hazardous_materials: profileContext.hazardousMaterials,
          operational_stage: profileContext.operationalStage,
        });

        const result = await identifyApprovals(business.id, profile.id);
        setApprovalsData(result);

        const chk = await generateChecklist(business.id, profile.id);
        setChecklistData(chk);
      } catch (err: any) {
        console.warn("Initialization warning:", err);
      } finally {
        setIsLoadingApprovals(false);
      }
    };

    initialize();
  }, []);

  const handleProfileIdentified = async (
    result: ApprovalIdentificationResult,
    ctx: typeof profileContext
  ) => {
    setApprovalsData(result);
    setProfileContext(ctx);
    setBusinessId(result.business_id);
    setActivePage("approvals");

    try {
      const chk = await generateChecklist(result.business_id, result.business_profile_id);
      setChecklistData(chk);
    } catch (err) {
      console.warn("Could not auto-generate checklist:", err);
    }
  };

  const handleGenerateChecklist = async () => {
    if (!approvalsData) return;
    setIsLoadingChecklist(true);
    setChecklistError(null);
    try {
      const chk = await generateChecklist(
        approvalsData.business_id,
        approvalsData.business_profile_id
      );
      setChecklistData(chk);
      setActivePage("checklist");
    } catch (err: any) {
      setChecklistError(err.message || "Failed to generate checklist.");
    } finally {
      setIsLoadingChecklist(false);
    }
  };

  const reloadChecklist = async () => {
    if (!businessId) return;
    try {
      const chk = await getChecklist(businessId);
      setChecklistData(chk);
    } catch (err) {
      console.warn("Could not reload checklist:", err);
    }
  };

  const handleNavigateToDocValidation = (item?: ChecklistItemResponse) => {
    if (item) setSelectedChecklistItem(item);
    setActivePage("documents");
  };

  return (
    <div className="min-h-screen bg-[#F4F6F9] flex flex-col font-sans">
      <Header />

      <div className="flex flex-1 w-full">
        {/* Sidebar Navigation */}
        <Sidebar
          activePage={activePage}
          onSelectPage={(id) => {
            if (id === "checklist" && businessId) reloadChecklist();
            setActivePage(id);
          }}
        />

        {/* Main Content Area */}
        <main className="flex-1 p-6 md:p-8 max-w-7xl mx-auto w-full overflow-y-auto">
          {/* Stepper Progress Bar (6 Stages) */}
          <Stepper
            currentStep={currentStep}
            onStepClick={(pageId) => {
              if (pageId === "checklist" && businessId) reloadChecklist();
              setActivePage(pageId);
            }}
          />

          {/* 1. Business Profile */}
          {activePage === "profile" && (
            <BusinessProfilePage onIdentified={handleProfileIdentified} />
          )}

          {/* 2. AI Approval Intelligence */}
          {activePage === "approvals" && (
            <ApprovalIntelPage
              data={approvalsData}
              profileContext={profileContext}
              isLoading={isLoadingApprovals}
              errorMessage={approvalError}
              onRetry={() => {
                setApprovalError(null);
                setActivePage("profile");
              }}
              onNavigateToProfile={() => setActivePage("profile")}
              onBack={() => setActivePage("profile")}
              onGenerateChecklist={handleGenerateChecklist}
            />
          )}

          {/* 3. Customised Checklist */}
          {activePage === "checklist" && (
            <ChecklistPage
              checklist={checklistData}
              businessId={businessId}
              isLoading={isLoadingChecklist}
              errorMessage={checklistError}
              onNavigateToDocValidation={handleNavigateToDocValidation}
              onRetry={() => {
                if (businessId) reloadChecklist();
              }}
              onBack={() => setActivePage("approvals")}
              onTrackApplication={() => setActivePage("sla")}
            />
          )}

          {/* 4. Intelligent Document Validation */}
          {activePage === "documents" && (
            <DocValidationPage
              businessId={businessId}
              selectedItem={selectedChecklistItem}
              onNavigateBackToChecklist={() => {
                reloadChecklist();
                setActivePage("checklist");
              }}
              onNavigateToTracking={() => setActivePage("sla")}
              onDocumentValidated={() => reloadChecklist()}
            />
          )}

          {/* 5. Application Tracking & SLA Monitoring */}
          {activePage === "sla" && (
            <SLATrackingPage
              businessId={businessId}
              approvalId={approvalsData?.approvals?.[0]?.approval_id}
              approvalName={
                approvalsData?.approvals?.[0]?.approval_name ||
                "Manufacturing License Approval"
              }
              checklistId={checklistData?.checklist_id}
              existingApplication={applicationData}
              onApplicationCreated={(app) => setApplicationData(app)}
              onNavigateToDocValidation={() => setActivePage("documents")}
              onBack={() => setActivePage("checklist")}
              onProceedToRenewals={() => setActivePage("renewals")}
            />
          )}

          {/* 6. Compliance & Renewals */}
          {activePage === "renewals" && (
            <RenewalsPage
              businessId={businessId}
              onBack={() => setActivePage("sla")}
              onNavigateToProfile={() => setActivePage("profile")}
            />
          )}
        </main>
      </div>
    </div>
  );
};

export default App;
