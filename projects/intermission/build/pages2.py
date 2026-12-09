"""Project Intermission's second batch in Project Thermostat's layout: Comparables, Reputation and geography, Research and
evidence, Documents. The facts are the v01 research (seller package, 19 market sources, nine fictional peers); figures that
the model also holds (EBITDA margin, net debt, checks) come from model.build() so the pages and the v02 workpaper agree."""
import pathlib

import model as m
import v01
from ui import (banner, body, callout, chart_stub, h3, header, kpi, kpi_grid, lab, lead, note, pct, row_of, section,
                table, text_table, usd, MONO)
from workbook import NAME

CRUMB = "Client: Buyer Co. / Deals / Project Intermission"
PILLS = ["Coursework · pre-G1", "Cinemas · Northern NJ, Westchester, Central NJ", "Fictional scenario"]
MAP_BASE = (pathlib.Path(__file__).with_name("map_base.svg")).read_text(encoding="utf-8").strip()


def src(*tags):
    """Source tags, linked to the Sources appendix."""
    return "".join(f'<a href="Sources.dc.html" style="{MONO}; font-size: 10.5px; font-weight: 500; text-decoration: none; color: #2A55B8; '
                   f'border: 1px solid #E4E7EC; border-radius: 4px; padding: 0 4px; margin-left: 3px; vertical-align: 1px">{t}</a>' for t in tags)


def mono(t):
    return f'<span style="{MONO}">{t}</span>'


def adj_margin():
    return m.ADJ_EBITDA_2025 / v01.HISTORY["Total revenue"][3]


# ---------- shared facts ----------

PEERS = [  # id, peer, region, screens, format
    ("CP-01", "Peer 1", "Westchester", 14, "Dine-in premium multiplex"),
    ("CP-02", "Peer 2", "Westchester", 8, "Independent multiplex"),
    ("CP-03", "Peer 3", "Westchester", 5, "Arthouse"),
    ("CP-04", "Peer 4", "Northern NJ", 12, "Family-owned multiplex"),
    ("CP-05", "Peer 5", "Northern NJ", 10, "Dine-in"),
    ("CP-06", "Peer 6", "Northern NJ", 6, "Nonprofit arthouse"),
    ("CP-07", "Peer 7", "Central NJ", 16, "Regional chain site"),
    ("CP-08", "Peer 8", "Central NJ", 8, "Independent multiplex"),
    ("CP-09", "Peer 9", "New York City", 9, "Boutique"),
]
REGIONS = [  # region, ABC site, site line, wage floor (with tags), retail rent (with tags)
    ("Northern NJ", "S1", "8 screens, landlord XYZ Realty (related party), lease expiry 2031.",
     "$15.92 in 2026, $16.48 from Jan 1, 2027" + src("S10"), "$27.95 per sq ft asking, vacancy 3.3%" + src("S16")),
    ("Westchester", "S2", "6 screens, third-party landlord, lease expiry 2029.",
     "$17.00 in 2026" + src("S12"), "$42.38 per sq ft asking, availability 5.69%" + src("S17")),
    ("New York City", None, "No ABC site here.", "$17.00 in 2026" + src("S12"), "Not scoped"),
    ("Long Island", None, "No ABC site here. Buyer Co. already operates here.", "$17.00 in 2026" + src("S12"), "Not scoped"),
    ("Central NJ", "S3", "4 screens, third-party landlord, lease expiry 2028.",
     "$15.92 in 2026, $16.48 from Jan 1, 2027" + src("S10"), lab("not_found_in_scoped_search")),
]

FACTS = [  # id, claim, entity, status, review
    ("F-0101", "FY2025 revenue of $9,450,000 (admissions, concessions and other)", "ABC", "management_provided_unreconciled", "Not tied to tax returns or bank statements"),
    ("F-0102", "FY2025 reported EBITDA of $1,125,820", "ABC", "management_provided_unreconciled", "Working basis set by the deal lead. Adjusted to $915,820 (Q-02, Q-05, Q-06)"),
    ("F-0103", "Attendance of 410,000 in FY2025, up 4.9%, and +4.5% in the FY2026 flash", "ABC", "requires_verification", "Open. Admissions by title requested (Q-01, Q-12)"),
    ("F-0104", "Site 1 pays XYZ Realty $380,000 a year. Market estimate is $560,000", "ABC / XYZ Realty", "requires_verification", "Open. Independent rent opinion needed (Q-02)"),
    ("F-0105", "Film rent payable of $410,000 at Dec 31, 2025, up from $290,000", "ABC", "management_provided_unreconciled", "Open. Aging by distributor needed (Q-03)"),
    ("F-0106", "11 of 18 screens run lamp-based projectors", "ABC", "company_claim", "Unreviewed. Install dates and service records needed (Q-04)"),
    ("F-0107", "Other revenue includes $120,000 of insurance proceeds in FY2025", "ABC", "management_provided_unreconciled", "Removed from adjusted EBITDA (Q-05)"),
    ("F-0108", "Owner draws about $90,000 a year more than a hired general manager would cost. Model adds it back", "ABC", "illustrative_assumption", "Analyst assumption. Seller to confirm pay (Q-06)"),
    ("F-0109", "Owner loans of $210,000 at 8%", "ABC", "management_provided_unreconciled", "Counted as debt (Q-07)"),
    ("F-0110", "Gift cards and memberships of $335,000 at Dec 31, 2025", "ABC", "management_provided_unreconciled", "Not deducted in base price. Decision open (Q-08)"),
    ("F-0111", "Gross debt of $2,520,000 and cash of $430,000, so net debt of $2,090,000", "ABC", "management_provided_unreconciled", "Debt balances not yet agreed to lender statements"),
    ("F-0112", "Leases run to 2031 (Site 1), 2029 (Site 2) and 2028 (Site 3)", "ABC", "management_provided_unreconciled", "Lease copies not received (Q-09)"),
    ("F-0113", "Liquor licenses are held at the sites. Transfer terms are not stated", "ABC", "requires_verification", "Question for counsel (Q-10)"),
    ("F-0114", "About 140 people employed, equal to about 52 full-time positions", "ABC", "management_provided_unreconciled", "Headcount by role not checked against payroll (Q-11)"),
    ("F-0115", "Film rent was 53% of admissions in FY2025, below the 58.0% seen at Public Circuit A", "ABC", "requires_verification", "Settlement sheets needed (Q-13)"),
    ("F-0201", "Domestic box office was about $8.6B in 2025, down 24% from $11.4B in 2019", "Market", "secondary_report", "Source S1. Not checked against the original data"),
    ("F-0202", "Domestic box office near $8.3B through Oct 30, 2026, could approach $9B", "Market", "secondary_report", "Source S2. A projection, not a result"),
    ("F-0203", "470.9M tickets in the first 30 weeks of 2026 against 747.3M in the same stretch of 2019", "Market", "secondary_report", "Source S3. Placer.ai measures visits and shows -27% versus 2019"),
    ("F-0204", "Average adult ticket $13.46 through July 30, premium formats $18.22", "Market", "secondary_report", "Source S3"),
    ("F-0205", "Public Circuit A U.S. segment FY2025: revenue $2,502.2M, attendance 120.3M, ticket $10.52, concessions $8.30 per patron", "Public Circuit A", "verified_public_record", "Earnings release (S4). Ratios derived by us"),
    ("F-0206", "Public Circuit A film rental and advertising were 58.0% of admissions and adjusted EBITDA margin was 18.5%", "Public Circuit A", "verified_public_record", "Derived by us from reported figures (S4)"),
    ("F-0207", "Public Circuit A trades at about 10.5x EV/EBITDA", "Public Circuit A", "secondary_report", "Source S5. EBITDA basis not verified. Not applied"),
    ("F-0208", "Public Circuit B has about 850 locations, closed 213 in five years and has about 85 leases up in 2026", "Public Circuit B", "secondary_report", "Source S8"),
    ("F-0209", "One major studio guarantees five weekends of exclusivity in 2026 and seven from 2027", "Market", "secondary_report", "Source S6. Other studios differ"),
    ("F-0210", "Typical film rental is 50% to 60% of admissions, with tentpoles asking more", "Market", "secondary_report", "Source S7. Dated 2017"),
    ("F-0211", "NJ minimum wage is $15.92 in 2026 and $16.48 from Jan 1, 2027", "Market", "verified_public_record", "State labor department announcement (S10)"),
    ("F-0212", "NY minimum wage is $17.00 in NYC, Long Island and Westchester in 2026", "Market", "secondary_report", "Sources S12 and S13"),
    ("F-0213", "Westchester retail asking rent $42.38 per sq ft, availability 5.69%", "Market", "secondary_report", "Source S17. Retail, not cinema, rents"),
    ("F-0214", "Northern NJ retail asking rent $27.95 per sq ft, vacancy 3.3%", "Market", "secondary_report", "Source S16. Retail, not cinema, rents"),
    ("F-0215", "Digital projector costs $65,000 to $110,000. Auditorium sound $30,000 to $145,000", "Market", "secondary_report", "Source S14"),
    ("F-0216", "Small theaters sell for 3x to 6x adjusted EBITDA and $200,000 to $500,000 per screen", "Market", "secondary_report", "Source S18. Broker rules of thumb, not deals"),
    ("F-0217", "Private theater deals 2012 to 2016 had a median MVIC/EBITDA of 9.3x", "Market", "secondary_report", "Source S19. Dated and larger deals. Not used"),
    ("F-0218", "Next change to the New York minimum wage after 2026", "Market", "not_found_in_scoped_search", "Not found. Check state labor department"),
    ("F-0219", "Cinema-specific lease rents in Central NJ", "Market", "not_found_in_scoped_search", "Not found. Needs a broker opinion"),
    ("F-0220", "Number of Public Circuit A and B sites near ABC", "Public Circuit A / B", "requires_verification", "Needs a drive-time study"),
    ("F-0221", "Nine peers, 88 screens, across Westchester, Northern NJ, Central NJ and New York City", "Peers", "fictional_scenario", "Invented for the scenario"),
]

REQUESTS = [  # id, document, answers, gate
    ("R-01", "Admissions by title, week and site, FY2023 to FY2026 year to date", "Q-01", "G2"),
    ("R-02", "Site 1 lease, side letters and any rent opinion", "Q-02", "G3"),
    ("R-03", "Film rent payable aging by distributor, with payment plans", "Q-03", "G3"),
    ("R-04", "Projector list with install dates, service records and vendor quotes", "Q-04", "G3"),
    ("R-05", "Insurance claim file for the FY2025 proceeds", "Q-05", "G2"),
    ("R-06", "Owner pay history and job description for a general manager", "Q-06", "G3"),
    ("R-07", "Owner loan agreements and intent at closing", "Q-07", "G3"),
    ("R-08", "Gift card and membership liability report with breakage history", "Q-08", "G3"),
    ("R-09", "All three leases with assignment and consent clauses", "Q-09", "G3"),
    ("R-10", "Liquor license copies and transfer rules", "Q-10", "G3"),
    ("R-11", "Pay scale by role, tip and overtime practice", "Q-11", "G2"),
    ("R-12", "Monthly FY2026 results and bank statements", "Q-12", "G2"),
    ("R-13", "Film settlement sheets and any minimum-run commitments", "Q-13", "G3"),
]


# ---------- Comparables ----------

CIRCUIT = [  # measure, Public Circuit A, ABC, reading
    ("Average ticket", "$10.52", "$12.60", "ABC prices higher, as expected in this region"),
    ("Concessions per patron", "$8.30", "$9.10", "ABC above, plausible for a boutique format"),
    ("Film rental as % of admissions", "58.0% (derived, includes advertising)", "53.0%", "ABC is lower. Booking terms need checking (Q-13)"),
    ("Concession cost as % of concession sales", "18.9% (derived)", "20.0%", "Close"),
    ("Adjusted EBITDA margin", "18.5% (derived)", pct(m.ADJ_EBITDA_2025 / v01.HISTORY["Total revenue"][3]), "Scale and rents explain much of the gap"),
    ("Capex", "$161.4M, about 6% of revenue (derived)", "3.5% of revenue modeled", "ABC's catch-up is priced separately (Q-04)"),
]

YARDSTICKS = [  # yardstick, range, how the model uses it
    ("Adjusted EBITDA multiple, small theaters", "3x to 6x" + src("S18"), f"Base {m.MULTIPLE:.1f}x on FY2026E, tested 4x to 6x"),
    ("Price per screen", "$200,000 to $500,000" + src("S18"), f"Base {usd(m.PER_SCREEN)}, tested $250,000 to $400,000"),
    ("Revenue multiple", "0.3x to 0.6x" + src("S18"), "Cross-check only"),
    ("Private deals 2012 to 2016 (median MVIC/EBITDA)", "9.3x, range 7.4x to 11.3x" + src("S19"), "Dated and larger deals. Not used"),
    ("Public Circuit A EV/EBITDA", "about 10.5x" + src("S5"), "Scale, liquidity and balance sheet differ. Not used"),
]


def comparables_page(M):
    screens = sum(p[3] for p in PEERS)
    rent_gap = 560000 - 380000
    out = [banner(), header(CRUMB, "Comparables · cinema peers in New York, Westchester and New Jersey", PILLS, button="Open comparables sheet"),
           callout("No regional deal multiple yet.",
                   "No cinema sale in this region discloses a price. The ranges below are broker and adviser rules of thumb: they set the width "
                   "of the price range on Valuation and model and are not evidence of what this deal should cost."),
           kpi_grid([
               kpi("ABC adjusted EBITDA margin", pct(adj_margin()), f"FY2025, {usd(m.ADJ_EBITDA_2025)} on {usd(v01.HISTORY['Total revenue'][3])}",
                   f"{NAME} › History", review=True),
               kpi("Public Circuit A margin", "18.5%", "U.S. segment FY2025, derived by us", "Source S4"),
               kpi("ABC film rent", "53.0%", "Of admissions. Circuit A: 58.0% (Q-13)", "Seller summary · S4", review=True),
               kpi("Site 1 rent below market", usd(rent_gap), "A year, $380,000 paid against $560,000 (Q-02)", "Rent schedule · analyst estimate", review=True),
           ])]

    rows = [(p[0], p[1], p[2], mono(p[3]), p[4], lab("fictional_scenario")) for p in PEERS]
    out.append(section("peers-h", f"Closest peers · nine fictional · {screens} screens",
                       lead("Invented for the scenario to give local context. They are not priced and carry no financials.") + "\n" +
                       text_table(["ID", "Peer", "Region", "Screens", "Format", "Label"], rows) + "\n" +
                       note('How many ABC patrons live near each peer has not been measured. Each region is on '
                            '<a href="Geography.dc.html" style="font-weight: 600">Reputation and geography</a>.'),
                       link=("Geography.dc.html", "See the map")))

    out.append(section("circuit-h", "A public circuit as a yardstick",
                       lead("Public Circuit A is a listed national chain. Its U.S. segment for FY2025 is the closest published benchmark for how a "
                            "scaled operator earns money." + src("S4")) + "\n" +
                       text_table(["Measure", "Public Circuit A, U.S. FY2025", "ABC FY2025", "Reading"],
                                  [(a, mono(b), mono(c), d) for a, b, c, d in CIRCUIT]) + "\n" +
                       note("Derived ratios are calculated by us from reported figures. Attendance was 120.3M and revenue $2,502.2M for the segment." + src("S4"))))

    out.append(section("yard-h", "What private sales have traded at",
                       text_table(["Yardstick", "Range", "How the model uses it"], YARDSTICKS) + "\n" +
                       note(f"The multiple and per-screen inputs are on the Assumptions sheet of {NAME}. They come from broker guides and a valuation firm, "
                            "not from closed transactions in this region."),
                       link=("Model.dc.html", "Open the model")))
    return out


# ---------- Reputation and geography ----------

def geography_page(M):
    by_region = {r[0]: [p for p in PEERS if p[2] == r[0]] for r in REGIONS}
    out = [banner(), header(CRUMB, "Reputation and geography · footprint, competitors and fit with Buyer Co.", PILLS, button=None),
           callout("Reputation cannot be tested yet.",
                   "Reviews, press and complaint searches wait for the NDA. Until then this page shows ABC's claimed footprint and the market "
                   "around it. The map is a schematic, not a geographic map.")]

    claims = [
        ("Sites and screens", "Three sites, 18 screens: Northern NJ (8), lower Westchester (6), Central NJ (4)", "Teaser", lab("company_claim")),
        ("Site 1 building", "Owned by XYZ Realty, a related party of the owner", "Rent schedule", lab("management_provided_unreconciled")),
        ("Programming", "First-run films with some specialty titles", "Teaser", lab("company_claim")),
        ("Average ticket", "$12.60 in FY2025", "Financial summary", lab("management_provided_unreconciled")),
        ("Competition", "Seller names no competitors. Site counts for Public Circuits A and B near ABC are unknown", "None", lab("requires_verification")),
    ]
    fit = [
        ("Footprint", "22 screens on Long Island and in Connecticut", "18 screens in NJ and Westchester", "No overlap in trade areas, so no closures expected"),
        ("Where savings could come from", "Film booking and purchasing at larger scale", "Pays 53% film rent, buys concessions alone", "Savings live in the bull case only"),
        ("Equipment", "Laser projection in most rooms", "11 of 18 screens lamp-based", "Buyer standard would raise the catch-up bill"),
    ]
    out.append(row_of(
        section("claim-h", "Footprint as claimed by the seller", text_table(["Item", "Claim", "Source", "Evidence status"], claims, min_width=560), flex="1 1 520px"),
        section("fit-h", "Fit with Buyer Co.", text_table(["Area", "Buyer Co.", "ABC", "Read"], fit, min_width=560) + "\n" +
                note("Buyer Co. facts are invented for the scenario. " + lab("fictional_scenario")), flex="1 1 520px")))

    out.append(section("map-h", "Map · ABC sites and peers by region",
                       f'<div style="overflow-x: auto; max-width: 720px">\n{MAP_BASE}\n</div>\n' +
                       note("■ ABC site &nbsp; ● peer. Public Circuit B has been closing New Jersey locations" + src("S8") +
                            ". Whether either public circuit runs a site near ABC is " + lab("requires_verification") + ".")))

    rows = [(r[0], ", ".join(p[1] for p in by_region[r[0]]) or "None", f"ABC {r[1]}" if r[1] else "None") for r in REGIONS]
    out.append(section("s3-h", "Peers by region", text_table(["Region", "Peers listed", "ABC site"], rows, min_width=560) + "\n" +
                       note("The markers on the map are drawn from this table. ABC site ids are from the rent schedule.")))

    cards = []
    for name, site, line, wage, rent in REGIONS:
        ps = by_region[name]
        head = f"{len(ps)} {'peer' if len(ps) == 1 else 'peers'}, {sum(p[3] for p in ps)} screens" if ps else "No peers in scope."
        tbl = text_table(["Peer", "Screens", "Format"], [(p[1], mono(p[3]), p[4]) for p in ps], min_width=360) if ps else ""
        sid = "rg-" + name.lower().replace(" ", "-")
        cards.append(section(sid, name, "\n".join(x for x in [
            body((f"<b>ABC {site}:</b> " if site else "") + line),
            note(f"Wage floor: {wage} · Retail rent: {rent}"),
            h3(head), tbl] if x), flex="1 1 420px"))
    out.append(row_of(*cards))
    return out


# ---------- Research and evidence ----------

BOX = [("2019", "11.4", "Actual"), ("2025", "8.6", "Actual"), ("2026 to Oct 30", "8.3", "Partial year")]


def evidence_page(M):
    seller = [f for f in FACTS if f[0].startswith("F-01")]
    market = [f for f in FACTS if not f[0].startswith("F-01")]
    status_n = lambda fs, st: sum(1 for f in fs if f[3] == st)
    out = [banner(), header(CRUMB, "Research and evidence register", PILLS, button=None),
           callout("Every market fact has a source. No seller fact is confirmed.",
                   "The register separates what the seller says from what we found in public sources. A " + lab("company_claim") +
                   " is never shown as fact; seller facts stay unreconciled until documents arrive."),
           kpi_grid([
               kpi("Facts in the register", str(len(FACTS)), f"{len(seller)} about ABC, {len(market)} about the market and peers", "Evidence register v01"),
               kpi("Seller facts confirmed", f"0 / {len(seller)}", f"{status_n(seller, 'requires_verification')} need verification", "Analyst review at G2", review=True),
               kpi("Public records", str(status_n(FACTS, "verified_public_record")), "Earnings release and state announcements", "Sources S4, S10"),
               kpi("Not found", str(status_n(FACTS, "not_found_in_scoped_search")), "Searched and not found; a broker or state check is next", "F-0218, F-0219"),
           ])]

    def reg(fs):
        return text_table(["ID", "Claim", "Entity", "Status", "Review"], [(f[0], f[1], f[2], lab(f[3]), f[4]) for f in fs], min_width=900)
    out.append(section("reg-h", f"About ABC · {len(seller)} seller facts", reg(seller) + "\n" +
                       note(f"The adjusted EBITDA, net debt and deductions these facts feed are on the Financials and Valuation and model pages ({NAME})."),
                       link=("Financials.dc.html", "Open Financials")))
    out.append(section("mkt-h", f"Market, public circuits and peers · {len(market)} facts", reg(market) + "\n" +
                       note('Each source tag is listed with its link on <a href="Sources.dc.html" style="font-weight: 600">Sources</a>.')))

    chart = section("ch-box-h", "Demand · US domestic box office",
                    chart_stub("box") + "\n" + h3("Figures behind the chart") + "\n" +
                    table(["$B", "Basis"], [(p, [v, b]) for p, v, b in BOX], min_width=360, first="Period") + "\n" +
                    note("Partial year shaded. Source S1 and S2 in the source list."), flex="1 1 480px")
    reading = section("read-h", "Reading the demand data", "\n".join([
        body("Domestic box office was about $8.6B in 2025, down 24% from 2019." + src("S1") + " By Oct 30, 2026 it stood near $8.3B and could approach $9B." + src("S2")),
        body("Attendance data disagree on how far below 2019 the market is. S&amp;P Global counted 470.9M tickets in the first 30 weeks of 2026 against 747.3M "
             "in the same stretch of 2019, while Placer.ai's foot-traffic data show visits down 27% from 2019 through July and up 8.1% on 2025." + src("S3") +
             " They measure different things, so the model does not lean on either."),
        body("The average adult ticket was $13.46 through July 30 and $18.22 for premium formats. ABC's $12.60 averages all ticket types, so the gap is not like for like." + src("S3")),
        callout("So what for ABC.", "ABC grew attendance from 391,000 to 410,000 (+4.9%) in FY2025 while the industry is still below 2019. "
                "Q-01 asks the seller for admissions by title to confirm that this is not one strong tentpole slate."),
    ]), flex="1 1 480px")
    out.append(row_of(chart, reading))

    out.append(row_of(
        section("win-h", "Windows", body("One major studio now guarantees five weekends of theatrical exclusivity for the rest of 2026 and seven weekends from 2027, "
                                         "and a specialty division has used a window of about 17 days." + src("S6") +
                                         " Shorter windows move people to streaming sooner, a risk to the base case's attendance growth."), flex="1 1 420px"),
        section("film-h", "Film rental", body("Typical North American rental runs 50% to 60% of admissions, with tentpoles asking more, for example 65% plus a "
                                              "four-week minimum in a widely reported 2017 case." + src("S7") +
                                              " That source is old. The model uses 53% in the base case and tests 51% to 55%."), flex="1 1 420px")))

    costs = [
        ("Minimum wage, NYC, Long Island, Westchester", "$17.00 from Jan 1, 2026", src("S12", "S13")),
        ("Minimum wage, New Jersey", "$15.92 in 2026, $16.48 from Jan 1, 2027", src("S10", "S11")),
        ("Westchester retail asking rent", "$42.38 per sq ft, availability 5.69%", src("S17")),
        ("Northern NJ retail asking rent", "$27.95 per sq ft, vacancy 3.3%", src("S16")),
        ("Digital projector", "$65,000 to $110,000 each", src("S14")),
        ("Auditorium sound, screen", "$30,000 to $145,000 and $12,000 to $100,000", src("S14")),
    ]
    out.append(section("cost-h", "Costs in the three target markets", text_table(["Item", "Value", "Source"], [(a, mono(b), c) for a, b, c in costs]) + "\n" +
                       note(f"One point of extra wage inflation lowers FY2027E adjusted EBITDA by about ${v01.WAGE_POINT_FY2027:,} (Sensitivities sheet of {NAME}).")))
    out.append(section("close-h", "Closures and consolidation", body(
        "Public Circuit B operates about 850 locations, closed 213 over five years, saw Q4 2025 attendance fall nearly 10% and had about 85 leases coming up in 2026." +
        src("S8") + " In New Jersey, closures included theaters in Ridgewood, Millburn and Maplewood, while others kept going." + src("S9") +
        " Loyalty programs reached 136 million members and a third of moviegoers go often." + src("S15"))))
    return out


# ---------- Documents ----------

def documents_page(M):
    n_checks = len(M["checks"])
    n_find = len(M["findings"])
    received = [
        ("ABC_Teaser.pdf", "Sell side", "3", "Three sites, 18 screens, programming mix, growth claims", lab("company_claim"), "01, 02, 09"),
        ("ABC_Financial_Summary_FY2022-FY2025.xlsx", "Sell side", "6 tabs", "Income statements, attendance and pricing, Dec 2025 balance sheet, debt schedule",
         lab("management_provided_unreconciled"), "04, 06"),
        ("ABC_Site_Rent_Schedule.pdf", "Sell side", "2", "Rent by site, expiry dates, note that Site 1 is leased from XYZ Realty", lab("management_provided_unreconciled"), "04, 08"),
        ("ABC_Equipment_List.pdf", "Sell side", "2", "Projectors by auditorium with install year", lab("company_claim"), "04, 06"),
        ("ABC_FY2026_Flash.pdf", "Sell side", "1", "Nine-month management flash", lab("requires_verification"), "04, 06"),
        ("Buyer_Co_Offer_Indication (email)", "Client", "1", f"About {usd(m.OFFER)} for 100% of the equity, existing debt stays", lab("fictional_scenario"), "01, 06"),
    ]
    built = [
        (NAME, "02_Data_and_Models", "Draft",
         f"Current. Three cases, full statements, DCF, matrices, returns and football field · {n_checks} / {n_checks} checks pass · {n_find} review findings"),
        ("MNA_Data_ProjectIntermission_PriceScenarios_v01", "02_Data_and_Models", "Superseded", "Replaced by v02. Its figures are carried into v02 unchanged"),
        ("MNA_Data_ProjectIntermissionFinancials_draft_v01", "02_Data_and_Models", "Draft", "15 seller facts · not yet reviewed"),
        ("MNA_Data_ProjectIntermissionComparables_draft_v01", "02_Data_and_Models", "Draft", "9 peers · 2 public circuits · 5 yardsticks"),
        ("MNA_Research_MarketEvidence_draft_v01", "01_Research_and_Notes", "Draft", "21 market facts · 19 sources"),
    ]
    out = [banner(), header(CRUMB, "Documents · what we hold on ABC Cinemas", PILLS, button=None),
           callout("Thin evidence base.", "Five seller files, none audited. There are no tax returns, ledgers, bank statements, lease copies or film "
                   "settlement sheets yet."),
           kpi_grid([
               kpi("Seller documents", "5", "Teaser, financials, rent, equipment, flash", "01_Research_and_Notes"),
               kpi("Seller facts reviewed", "0 / 15", "All unreconciled; analyst review at G2", "Evidence register", review=True),
               kpi("Documents requested", str(len(REQUESTS)), "Drafted from the QoE items, not sent", "Request tracker"),
               kpi("Model checks", f"{n_checks} / {n_checks}", f"{n_find} review findings open", NAME),
           ])]
    out.append(section("rcv-h", "Received", text_table(["File", "From", "Pages", "Content", "Evidence status", "Used in"], received, min_width=900) + "\n" +
                       callout("Fictional package.", "All seller files are invented for this scenario. In a real deal they would arrive as a blind package "
                               "with names removed, and no one would try to identify the target.")))
    out.append(section("req-h", "Requested from the seller (draft, not sent)",
                       text_table(["ID", "Document", "Answers", "Gate"], [(r[0], r[1], r[2], mono(r[3])) for r in REQUESTS]) + "\n" +
                       note("Status, owner and replies for each request are on the Request tracker."),
                       link=("Requests.dc.html", "Open the request tracker")))
    out.append(section("built-h", "Built from the documents",
                       text_table(["Workpaper", "Folder", "Stage", "Status"], [(f'<span style="{MONO}; font-size: 12px">{a}</span>', b, c, d) for a, b, c, d in built], min_width=900) + "\n" +
                       note("The newest version of each workpaper is the one the live app reads.")))
    return out


# ---------- Questions to ask (appendix) ----------

def questions_page(M):
    """The seller's open quality-of-earnings questions and the client's decisions the price rests on, as Project Thermostat's
    appendix sets them out. Every setting named is the model's own, with its cell in the v02 price workbook."""
    import pages  # the QoE list and workbook cells live there
    C = M["cases"]
    ret = M["returns"]["offer"]["rows"][2][1]["base"]
    out = [banner(), header(CRUMB + " / Questions to ask", "Questions to ask · the seller and the client", PILLS, button=None)]
    seller = [(q[0], esc_(q[1]), q[2].title(), esc_(q[3]), esc_(q[4])) for q in pages.QOE]
    out.append(section("seller-h", f"For the seller · ABC Cinemas · {len(seller)} questions",
                       lead("The quality-of-earnings issues, highest first as the model rates them. Under each is the document that would settle it and what the price assumes until then.")
                       + "\n" + text_table(["#", "What we see", "Priority", "Ask for", "What the model assumes today"], seller, min_width=980)
                       + "\n" + note(f"Issues from the Financials and QoE screen; documents are the R numbers on the Documents screen. Workpaper {NAME}."),
                       link=("Documents.dc.html", "Open the request list")))
    cat = M["cases"]["base"]
    client = [
        ("C-01", "Is about $2,000,000 for all of the equity still where you want to be?", f"Client's offer {usd(m.OFFER)}; the base case is {usd(cat['equity'])}, "
         f"{usd(cat['equity'] - m.OFFER)} above it.", "Client's price, on every page", pages.ref("v-Client's offer@1")),
        ("C-02", f"How much of the {usd(m.CATCHUP)} projector catch-up should come off the price?", f"{pct(m.CATCHUP_SHARE, d=0)} ({usd(m.CATCHUP * m.CATCHUP_SHARE)}): "
         f"{m.PROJECTORS} projectors at {usd(m.PROJECTOR_COST)}, shared with the seller.", "Dashboard: share of projector catch-up deducted", pages.ref("v-Catch-up capex deducted@1")),
        ("C-03", "Should savings Buyer Co. brings stay out of the price?", "Yes: they appear in the bull case only, so the seller is not paid for value the buyer creates.",
         "Dashboard: start from Bull", "Forecast Bull"),
        ("C-04", "Do you accept one third each for the three methods?", f"DCF {usd(C['base']['dcf_ev'])}, {mult_(m.MULTIPLE)} FY2026E adjusted EBITDA {usd(C['base']['eve_ev'])}, "
         f"{usd(m.PER_SCREEN)} a screen {usd(C['base']['screen_ev'])}.", "Dashboard: method weights", pages.ref("v-Weighted enterprise value@1")),
        ("C-05", f"Is {mult_(m.MULTIPLE)} EBITDA and {usd(m.PER_SCREEN)} a screen what you would pay for a small independent?",
         "The middle of the published 3x to 6x range for small theaters; the per-screen figure is an adviser rule of thumb.", "Dashboard: multiple and value per screen",
         pages.ref("v-EV / EBITDA enterprise value@1")),
        ("C-06", f"Is {pct(m.RATE)} the return you require, with {pct(m.GROWTH, d=2)} growth after FY2029E?", "Both are the v01 settings.",
         "Dashboard: discount rate and long-run growth", pages.ref("v-DCF enterprise value@1")),
        ("C-07", "What return do you need on the cash you put in?", f"At the offer and a {mult_(m.MULTIPLE)} exit after four years the base case returns "
         f"{mult_(ret[1], 2)} the money, {pct(ret[2])} a year, after paying for all {m.PROJECTORS} projectors.", "Valuation and model: buyer returns", pages.ref("ret-offer-5.0")),
    ]
    out.append(section("client-h", f"For the client · Buyer Co. · {len(client)} questions",
                       lead("The decisions the price rests on. Each is a setting in the model today; the answer sets it.")
                       + "\n" + text_table(["#", "Question for the client", "What the model assumes today", "Where it is used", "Workpaper cell"],
                                           [(i, esc_(q), esc_(a), esc_(w), f'<span style="{MONO}; font-size: 12px">{esc_(c)}</span>') for i, q, a, w, c in client], min_width=980)
                       + "\n" + note(f"Settings from {NAME}. Answers change the dashboard first, then the workpaper in a new version."),
                       link=("Dashboard.dc.html", "Open the dashboard")))
    where = [("Documents requested from the seller", "Documents", "The R numbers above, with the gate each one closes"),
             ("Request tracker", "Requests", "Who was asked, when, and what came back"),
             ("Questions and answers", "QA", "How each figure is built, with its workpaper cell"),
             ("Sources", "Sources", "The market sources and what each one supports")]
    out.append(section("where-h", "Where the full lists are", text_table(["List", "Screen", "What it holds"],
                       [(a, f'<a href="{s}.dc.html" style="color: #2A55B8; font-weight: 600">{s}</a>', c) for a, s, c in where], min_width=700)))
    return out


def esc_(t):
    import html
    return html.escape(str(t), quote=False)


def mult_(v, d=1):
    return f"{v:.{d}f}x"
