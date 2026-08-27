import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.domains.approvals.models import (
    Approval,
    ApprovalDependency,
    ApprovalRequirement,
    Authority,
)
from app.domains.regulations.models import (
    Regulation,
    RegulatoryCondition,
    RegulatoryRule,
)

logger = logging.getLogger(__name__)


async def seed_regulatory_prototype_data(db: AsyncSession) -> None:
    """Seed initial DEMO / PROTOTYPE authorities, regulations, approvals, requirements, and rules."""

    # Check if data is already seeded
    existing = await db.execute(select(Authority).limit(1))
    if existing.scalar_one_or_none() is not None:
        logger.info("Regulatory prototype data already seeded. Skipping.")
        return

    logger.info("Seeding prototype regulatory authorities, approvals, rules, and conditions...")

    # 1. Authorities
    moefcc = Authority(
        code="AUTH_MOEFCC",
        name="Ministry of Environment, Forest and Climate Change (MoEFCC)",
        jurisdiction_level="CENTRAL",
        state=None,
        website_url="https://moef.gov.in",
    )
    tnpcb = Authority(
        code="AUTH_TNPCB",
        name="Tamil Nadu Pollution Control Board (TNPCB)",
        jurisdiction_level="STATE",
        state="Tamil Nadu",
        website_url="https://tnpcb.gov.in",
    )
    peso = Authority(
        code="AUTH_PESO",
        name="Petroleum and Explosives Safety Organization (PESO)",
        jurisdiction_level="CENTRAL",
        state=None,
        website_url="https://peso.gov.in",
    )
    tn_fire = Authority(
        code="AUTH_TN_FIRE",
        name="Tamil Nadu Fire and Rescue Services Department",
        jurisdiction_level="STATE",
        state="Tamil Nadu",
        website_url="https://tnfrs.tn.gov.in",
    )
    dishd = Authority(
        code="AUTH_DISHD",
        name="Directorate of Industrial Safety and Health (DISH - TN)",
        jurisdiction_level="STATE",
        state="Tamil Nadu",
        website_url="https://dish.tn.gov.in",
    )

    db.add_all([moefcc, tnpcb, peso, tn_fire, dishd])
    await db.flush()

    # 2. Approvals & Requirements
    # Approval 1: Environmental Clearance (MoEFCC)
    appr_ec = Approval(
        code="APPR_EC_RED",
        name="Environmental Clearance (Category A/B1 - Red Industry)",
        authority_id=moefcc.id,
        category="Environmental",
        description="Statutory environmental clearance for highly polluting / Red category manufacturing units.",
        validity_period_months=84,
        renewal_required=False,
        inspection_required=True,
        source_reference="DEMO-MOEFCC-EIA-2006-SEC-4",
    )
    db.add(appr_ec)
    await db.flush()

    req_ec_1 = ApprovalRequirement(
        approval_id=appr_ec.id,
        requirement_type="DOCUMENT",
        name="Comprehensive Environment Impact Assessment (EIA) Report",
        description="Detailed baseline environmental monitoring and impact mitigation study.",
        mandatory=True,
        source_reference="DEMO-MOEFCC-EIA-2006-ANNEX-1",
    )
    req_ec_2 = ApprovalRequirement(
        approval_id=appr_ec.id,
        requirement_type="DOCUMENT",
        name="Risk Assessment & Disaster Management Plan (DMP)",
        description="On-site emergency response plan and hazard operability (HAZOP) report.",
        mandatory=True,
        source_reference="DEMO-MOEFCC-EIA-2006-ANNEX-2",
    )
    req_ec_3 = ApprovalRequirement(
        approval_id=appr_ec.id,
        requirement_type="FORM",
        name="Form-1 & Proposed Terms of Reference (ToR)",
        description="Standard MoEFCC project screening application format.",
        mandatory=True,
        source_reference="DEMO-MOEFCC-FORM-1",
    )
    db.add_all([req_ec_1, req_ec_2, req_ec_3])

    # Approval 2: TNPCB Consent to Establish (CTE)
    appr_cte = Approval(
        code="APPR_TNPCB_CTE",
        name="Consent to Establish (CTE) - Water & Air Acts",
        authority_id=tnpcb.id,
        category="Pollution Control",
        description="Pollution control clearance required prior to industrial plant construction in Tamil Nadu.",
        validity_period_months=60,
        renewal_required=False,
        inspection_required=True,
        source_reference="DEMO-TNPCB-WATER-AIR-ACTS-SEC-25",
    )
    db.add(appr_cte)
    await db.flush()

    req_cte_1 = ApprovalRequirement(
        approval_id=appr_cte.id,
        requirement_type="DOCUMENT",
        name="Effluent Treatment Plant (ETP) / ZLD Engineering Design",
        description="Detailed mass balance and wastewater zero-liquid-discharge engineering layout.",
        mandatory=True,
        source_reference="DEMO-TNPCB-TECH-GUIDELINE-ETP",
    )
    req_cte_2 = ApprovalRequirement(
        approval_id=appr_cte.id,
        requirement_type="DOCUMENT",
        name="Air Pollution Control Measures (APCM) Layout & Stack Drawings",
        description="Scrubber, bag filter, and emission dispersion modeling report.",
        mandatory=True,
        source_reference="DEMO-TNPCB-TECH-GUIDELINE-AIR",
    )
    req_cte_3 = ApprovalRequirement(
        approval_id=appr_cte.id,
        requirement_type="FORM",
        name="Combined Application Form (CAF - CTE)",
        description="Single window application form for industrial CTE in Tamil Nadu.",
        mandatory=True,
        source_reference="DEMO-TNPCB-CAF-CTE",
    )
    db.add_all([req_cte_1, req_cte_2, req_cte_3])

    # Dependency: CTE depends on Environmental Clearance
    dep_cte_ec = ApprovalDependency(
        approval_id=appr_cte.id,
        depends_on_approval_id=appr_ec.id,
        dependency_type="PREREQUISITE",
        description="Environmental Clearance must be obtained before TNPCB CTE grant.",
    )
    db.add(dep_cte_ec)

    # Approval 3: Hazardous Waste Authorization
    appr_haz = Approval(
        code="APPR_HAZ_AUTH",
        name="Hazardous Waste Management Authorization (Form 1)",
        authority_id=tnpcb.id,
        category="Waste Management",
        description="Authorization for handling, generation, storage, and packaging of hazardous wastes.",
        validity_period_months=60,
        renewal_required=True,
        inspection_required=True,
        source_reference="DEMO-HWMR-2016-RULE-6",
    )
    db.add(appr_haz)
    await db.flush()

    req_haz_1 = ApprovalRequirement(
        approval_id=appr_haz.id,
        requirement_type="DOCUMENT",
        name="Hazardous Waste Inventory & Storage Facility Specification",
        description="Specification of impervious flooring, leachate collection, and container labeling.",
        mandatory=True,
        source_reference="DEMO-HWMR-2016-SCH-1",
    )
    req_haz_2 = ApprovalRequirement(
        approval_id=appr_haz.id,
        requirement_type="DOCUMENT",
        name="Common TSDF Membership Agreement",
        description="Agreement with authorized hazardous waste incinerator/landfill operator.",
        mandatory=True,
        source_reference="DEMO-HWMR-2016-TSDF-MOU",
    )
    db.add_all([req_haz_1, req_haz_2])

    dep_haz_cte = ApprovalDependency(
        approval_id=appr_haz.id,
        depends_on_approval_id=appr_cte.id,
        dependency_type="PREREQUISITE",
        description="Valid CTE or CTO is a prerequisite for Hazardous Waste Authorization.",
    )
    db.add(dep_haz_cte)

    # Approval 4: PESO Storage Clearance
    appr_peso = Approval(
        code="APPR_PESO_STORAGE",
        name="PESO Hazardous Chemical & Pressure Vessel Storage License",
        authority_id=peso.id,
        category="Chemical Safety",
        description="Statutory approval for bulk storage of flammable, toxic, and pressurized chemicals.",
        validity_period_months=36,
        renewal_required=True,
        inspection_required=True,
        source_reference="DEMO-PESO-SMPV-2016-RULE-18",
    )
    db.add(appr_peso)
    await db.flush()

    req_peso_1 = ApprovalRequirement(
        approval_id=appr_peso.id,
        requirement_type="DOCUMENT",
        name="Fabrication & Hydrostatic Test Certificate for Storage Vessels",
        description="Certificates signed by a recognized third-party inspecting agency.",
        mandatory=True,
        source_reference="DEMO-PESO-SMPV-CERTS",
    )
    req_peso_2 = ApprovalRequirement(
        approval_id=appr_peso.id,
        requirement_type="DOCUMENT",
        name="Site Safety Clearance Drawing with Specified Safety Distances",
        description="Topographic site plan highlighting clear safety isolation zones.",
        mandatory=True,
        source_reference="DEMO-PESO-DISTANCE-MATRIX",
    )
    db.add_all([req_peso_1, req_peso_2])

    # Approval 5: Fire & Safety NOC
    appr_fire = Approval(
        code="APPR_TN_FIRE_NOC",
        name="Fire & Safety No Objection Certificate (TNFRS)",
        authority_id=tn_fire.id,
        category="Fire Safety",
        description="Fire safety layout and compliance certification for manufacturing plants in Tamil Nadu.",
        validity_period_months=12,
        renewal_required=True,
        inspection_required=True,
        source_reference="DEMO-TNFRS-FIRE-ACT-RULE-13",
    )
    db.add(appr_fire)
    await db.flush()

    req_fire_1 = ApprovalRequirement(
        approval_id=appr_fire.id,
        requirement_type="DOCUMENT",
        name="Fire Hydrant, Sprinkler & Alarm System Engineering Plan",
        description="Hydraulic calculation sheet and fire fighting network schematic.",
        mandatory=True,
        source_reference="DEMO-TNFRS-NBC-PART-IV",
    )
    db.add(req_fire_1)

    # Approval 6: Factory Plan Approval
    appr_dish = Approval(
        code="APPR_FACTORY_PLAN",
        name="Factory Plan Approval & Safety Clearance (DISH)",
        authority_id=dishd.id,
        category="Industrial Safety",
        description="Approval of site layout and worker occupational safety mechanisms under the Factories Act.",
        validity_period_months=12,
        renewal_required=True,
        inspection_required=True,
        source_reference="DEMO-TN-FACTORIES-RULES-SEC-6",
    )
    db.add(appr_dish)
    await db.flush()

    req_dish_1 = ApprovalRequirement(
        approval_id=appr_dish.id,
        requirement_type="DOCUMENT",
        name="Manufacturing Process Flow Chart & Plant Machinery Layout",
        description="Clear delineation of machinery, ventilation, and emergency exits.",
        mandatory=True,
        source_reference="DEMO-TN-FACTORIES-FORM-1",
    )
    db.add(req_dish_1)

    # 3. Regulations
    reg_eia = Regulation(
        code="REG_EIA_2006",
        title="Environment Impact Assessment Notification (EIA 2006)",
        description="Central regulatory notification for prior environmental clearance.",
        jurisdiction="NATIONAL",
        state=None,
        version="2006.1",
        source_reference="DEMO-MOEFCC-EIA-2006-GAZETTE",
    )
    reg_tnpcb = Regulation(
        code="REG_TNPCB_ACTS",
        title="Water & Air (Prevention & Control of Pollution) Acts - TNPCB Mandate",
        description="State statutory requirements for industrial pollution control.",
        jurisdiction="STATE",
        state="Tamil Nadu",
        version="1981.4",
        source_reference="DEMO-TNPCB-ACTS-COMPENDIUM",
    )
    reg_haz = Regulation(
        code="REG_HAZ_2016",
        title="Hazardous and Other Wastes Management Rules, 2016",
        description="Framework governing generation and treatment of industrial hazardous wastes.",
        jurisdiction="NATIONAL",
        state=None,
        version="2016.2",
        source_reference="DEMO-HWMR-2016-GAZETTE",
    )
    reg_peso = Regulation(
        code="REG_PESO_RULES",
        title="Static and Mobile Pressure Vessels (Unfired) Rules & Petroleum Act",
        description="Safety standards for hazardous substance storage and handling.",
        jurisdiction="NATIONAL",
        state=None,
        version="2016.1",
        source_reference="DEMO-PESO-RULES-BOOK",
    )
    reg_fire = Regulation(
        code="REG_TN_FIRE_ACT",
        title="Tamil Nadu Fire Service Act & Industrial Life Safety Mandates",
        description="Fire prevention and fire safety measures in industrial buildings.",
        jurisdiction="STATE",
        state="Tamil Nadu",
        version="2020.1",
        source_reference="DEMO-TNFRS-RULES-2020",
    )
    reg_factories = Regulation(
        code="REG_TN_FACTORIES",
        title="The Factories Act, 1948 & Tamil Nadu Factories Rules, 1950",
        description="Statutory standards for industrial infrastructure and labor safety.",
        jurisdiction="STATE",
        state="Tamil Nadu",
        version="1950.5",
        source_reference="DEMO-TN-FACTORIES-ACT-COMPENDIUM",
    )
    db.add_all([reg_eia, reg_tnpcb, reg_haz, reg_peso, reg_fire, reg_factories])
    await db.flush()

    # 4. Deterministic Rules & Conditions

    # Rule 1: Environmental Clearance for Large Chemical Industry
    rule_1 = RegulatoryRule(
        rule_id="RULE_ENV_CHEM_LARGE",
        regulation_id=reg_eia.id,
        approval_id=appr_ec.id,
        name="Environmental Clearance for Large Chemical Projects with Hazardous Materials",
        reason="Chemical manufacturing units with large project scales and hazardous chemical involvement trigger Category A/B1 Environmental Clearance.",
        source_reference="DEMO-MOEFCC-EIA-2006-SCH-5",
        priority=10,
    )
    db.add(rule_1)
    await db.flush()

    c1_1 = RegulatoryCondition(
        rule_id=rule_1.id, field_name="industry", operator="EQUALS", expected_value="chemical"
    )
    c1_2 = RegulatoryCondition(
        rule_id=rule_1.id, field_name="project_size", operator="EQUALS", expected_value="large"
    )
    c1_3 = RegulatoryCondition(
        rule_id=rule_1.id, field_name="hazardous_materials", operator="IS_TRUE", expected_value="true"
    )
    db.add_all([c1_1, c1_2, c1_3])

    # Rule 2: TNPCB Consent to Establish for Chemical Manufacturing in Tamil Nadu
    rule_2 = RegulatoryRule(
        rule_id="RULE_TNPCB_CTE_CHEMICAL",
        regulation_id=reg_tnpcb.id,
        approval_id=appr_cte.id,
        name="TNPCB Consent to Establish for Chemical Manufacturing",
        reason="All chemical manufacturing enterprises operating in Tamil Nadu must obtain Consent to Establish (CTE) before beginning construction.",
        source_reference="DEMO-TNPCB-WATER-ACT-SEC-25",
        priority=20,
    )
    db.add(rule_2)
    await db.flush()

    c2_1 = RegulatoryCondition(
        rule_id=rule_2.id, field_name="industry", operator="EQUALS", expected_value="chemical"
    )
    c2_2 = RegulatoryCondition(
        rule_id=rule_2.id, field_name="location_state", operator="EQUALS", expected_value="Tamil Nadu"
    )
    db.add_all([c2_1, c2_2])

    # Rule 3: Hazardous Waste Authorization
    rule_3 = RegulatoryRule(
        rule_id="RULE_HAZ_MATERIAL_AUTH",
        regulation_id=reg_haz.id,
        approval_id=appr_haz.id,
        name="Hazardous Waste Management Authorization",
        reason="Any enterprise handling or generating hazardous materials requires statutory Hazardous Waste Management Authorization.",
        source_reference="DEMO-HWMR-2016-SEC-6",
        priority=30,
    )
    db.add(rule_3)
    await db.flush()

    c3_1 = RegulatoryCondition(
        rule_id=rule_3.id, field_name="hazardous_materials", operator="IS_TRUE", expected_value="true"
    )
    db.add(c3_1)

    # Rule 4: PESO Chemical Storage Clearance
    rule_4 = RegulatoryRule(
        rule_id="RULE_PESO_HAZ_STORAGE",
        regulation_id=reg_peso.id,
        approval_id=appr_peso.id,
        name="PESO Hazardous Chemical & Pressure Storage Clearance",
        reason="Chemical facilities handling hazardous materials require PESO clearance for storage and handling infrastructure.",
        source_reference="DEMO-PESO-SMPV-SEC-3",
        priority=40,
    )
    db.add(rule_4)
    await db.flush()

    c4_1 = RegulatoryCondition(
        rule_id=rule_4.id, field_name="industry", operator="EQUALS", expected_value="chemical"
    )
    c4_2 = RegulatoryCondition(
        rule_id=rule_4.id, field_name="hazardous_materials", operator="IS_TRUE", expected_value="true"
    )
    db.add_all([c4_1, c4_2])

    # Rule 5: Fire NOC for Hazardous Occupancies in Tamil Nadu
    rule_5 = RegulatoryRule(
        rule_id="RULE_FIRE_NOC_HAZ_TN",
        regulation_id=reg_fire.id,
        approval_id=appr_fire.id,
        name="Fire & Rescue Services NOC for Hazardous Facilities in Tamil Nadu",
        reason="Industrial installations in Tamil Nadu handling hazardous chemicals require mandatory Fire NOC.",
        source_reference="DEMO-TNFRS-FIRE-ACT-SEC-13",
        priority=50,
    )
    db.add(rule_5)
    await db.flush()

    c5_1 = RegulatoryCondition(
        rule_id=rule_5.id, field_name="location_state", operator="EQUALS", expected_value="Tamil Nadu"
    )
    c5_2 = RegulatoryCondition(
        rule_id=rule_5.id, field_name="hazardous_materials", operator="IS_TRUE", expected_value="true"
    )
    db.add_all([c5_1, c5_2])

    # Rule 6: Factory Plan Approval for Large Projects
    rule_6 = RegulatoryRule(
        rule_id="RULE_FACTORY_PLAN_LARGE",
        regulation_id=reg_factories.id,
        approval_id=appr_dish.id,
        name="Factory Plan Approval for Large Industrial Projects",
        reason="Large scale manufacturing units must obtain DISH Factory Plan approval before erecting machinery.",
        source_reference="DEMO-TN-FACTORIES-SEC-6",
        priority=60,
    )
    db.add(rule_6)
    await db.flush()

    c6_1 = RegulatoryCondition(
        rule_id=rule_6.id, field_name="project_size", operator="EQUALS", expected_value="large"
    )
    db.add(c6_1)

    await db.commit()
    logger.info("Prototype regulatory data seeded successfully!")
