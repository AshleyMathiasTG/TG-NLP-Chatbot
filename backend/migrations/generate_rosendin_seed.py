from pathlib import Path

#!/usr/bin/env python3
"""
Rosendin Electric — PostgreSQL Database Seed Generator
Generates 300-500 realistic records per table
"""
import random
from datetime import date, timedelta
import math

random.seed(42)
sql_parts = []

# ─── helpers ────────────────────────────────────────────────────────────────
def e(s): sql_parts.append(s)
def q(s):
    if s is None: return 'NULL'
    return "'" + str(s).replace("'", "''") + "'"
def n(v, d=2):
    if v is None: return 'NULL'
    return str(round(float(v), d))
def dt(v):
    if v is None: return 'NULL'
    return "'" + str(v) + "'"
def b(v): return 'TRUE' if v else 'FALSE'
def rd(start, end):
    if isinstance(start, str): start = date.fromisoformat(start)
    if isinstance(end, str): end = date.fromisoformat(end)
    d = (end - start).days
    if d <= 0: return start
    return start + timedelta(days=random.randint(0, d))
def rc(lst): return random.choice(lst)
def ri(lo, hi): return random.randint(lo, hi)
def rf(lo, hi, dec=2): return round(random.uniform(lo, hi), dec)
def rg(mean, std, dec=2, lo=None, hi=None):
    v = round(random.gauss(mean, std), dec)
    if lo is not None: v = max(lo, v)
    if hi is not None: v = min(hi, v)
    return v

def ins(table, cols, rows, chunk=80):
    for i in range(0, len(rows), chunk):
        c = rows[i:i+chunk]
        vals = ',\n  '.join('(' + ', '.join(str(x) for x in row) + ')' for row in c)
        e(f"INSERT INTO {table} ({', '.join(cols)}) VALUES\n  {vals};")
    e('')

# ─── source data ───────────────────────────────────────────────────────────
REGIONS = [
    ('SW-SJ',  'Southwest — San Jose',       'San Jose',    'CA', 'America/Los_Angeles'),
    ('SW-LA',  'Southwest — Los Angeles',    'Los Angeles', 'CA', 'America/Los_Angeles'),
    ('SW-LV',  'Southwest — Las Vegas',      'Las Vegas',   'NV', 'America/Los_Angeles'),
    ('SW-PHX', 'Southwest — Phoenix',        'Phoenix',     'AZ', 'America/Phoenix'),
    ('NW-SEA', 'Northwest — Seattle',        'Seattle',     'WA', 'America/Los_Angeles'),
    ('NW-PDX', 'Northwest — Portland',       'Portland',    'OR', 'America/Los_Angeles'),
    ('SC-DAL', 'South Central — Dallas',     'Dallas',      'TX', 'America/Chicago'),
    ('SC-AUS', 'South Central — Austin',     'Austin',      'TX', 'America/Chicago'),
    ('SC-HOU', 'South Central — Houston',    'Houston',     'TX', 'America/Chicago'),
    ('SE-ATL', 'Southeast — Atlanta',        'Atlanta',     'GA', 'America/New_York'),
    ('SE-RIC', 'Southeast — Richmond',       'Richmond',    'VA', 'America/New_York'),
    ('SE-NSH', 'Southeast — Nashville',      'Nashville',   'TN', 'America/Chicago'),
    ('MW-CHI', 'Midwest — Chicago',          'Chicago',     'IL', 'America/Chicago'),
    ('MW-DEN', 'Mountain — Denver',          'Denver',      'CO', 'America/Denver'),
    ('NE-BOS', 'Northeast — Boston',         'Boston',      'MA', 'America/New_York'),
    ('NE-NYC', 'Northeast — New York City',  'New York',    'NY', 'America/New_York'),
    ('NE-DC',  'Northeast — Washington DC',  'Washington',  'DC', 'America/New_York'),
    ('MW-DET', 'Midwest — Detroit',          'Detroit',     'MI', 'America/Detroit'),
    ('SE-MIA', 'Southeast — Miami',          'Miami',       'FL', 'America/New_York'),
    ('MW-MIN', 'Midwest — Minneapolis',      'Minneapolis', 'MN', 'America/Chicago'),
]
N_REGIONS = len(REGIONS)

COST_CODES = [
    # Labor
    ('01-100','Foreman Labor','Labor','HR'),
    ('01-110','Journeyman Labor','Labor','HR'),
    ('01-120','Apprentice Labor','Labor','HR'),
    ('01-130','Master Electrician Labor','Labor','HR'),
    ('01-140','General Foreman Labor','Labor','HR'),
    ('01-150','Superintendent Labor','Labor','HR'),
    ('01-200','Per Diem / Travel','Labor','EA'),
    ('01-210','Overtime Premium','Labor','HR'),
    # Materials
    ('02-100','Conduit — EMT','Material','LF'),
    ('02-110','Conduit — RMC','Material','LF'),
    ('02-120','Conduit — PVC','Material','LF'),
    ('02-130','Conduit — Flex','Material','LF'),
    ('02-200','Wire — THHN #12','Material','LF'),
    ('02-210','Wire — THHN #10','Material','LF'),
    ('02-220','Wire — THHN #8','Material','LF'),
    ('02-230','Wire — THHN #6','Material','LF'),
    ('02-240','Wire — THHN #4','Material','LF'),
    ('02-250','Wire — THHN #2','Material','LF'),
    ('02-260','Wire — THHN #1/0','Material','LF'),
    ('02-270','Wire — THHN #4/0','Material','LF'),
    ('02-280','Wire — 500 kcmil','Material','LF'),
    ('02-300','Conduit Fittings','Material','EA'),
    ('02-310','Wire Devices — Receptacles','Material','EA'),
    ('02-320','Wire Devices — Switches','Material','EA'),
    ('02-330','Wiring Devices — GFCI','Material','EA'),
    ('02-400','Lighting Fixtures','Material','EA'),
    ('02-410','Emergency Lighting','Material','EA'),
    ('02-420','Exit Signs','Material','EA'),
    ('02-500','Panel Boards','Material','EA'),
    ('02-510','Motor Control Centers','Material','EA'),
    ('02-520','Switchgear','Material','EA'),
    ('02-530','Transformers','Material','EA'),
    ('02-540','Automatic Transfer Switches','Material','EA'),
    ('02-600','Cable Trays','Material','LF'),
    ('02-610','Wireways','Material','LF'),
    ('02-700','Fire Alarm Devices','Material','EA'),
    ('02-710','Fire Alarm Panels','Material','EA'),
    ('02-800','Data/Low Voltage Cabling','Material','LF'),
    ('02-810','Data Racks & Enclosures','Material','EA'),
    ('02-900','Grounding & Bonding','Material','EA'),
    # Equipment
    ('03-100','Scissor Lift Rental','Equipment','DAY'),
    ('03-110','Boom Lift Rental','Equipment','DAY'),
    ('03-120','Fork Lift Rental','Equipment','DAY'),
    ('03-130','Cable Pulling Equipment','Equipment','DAY'),
    ('03-140','Conduit Bender','Equipment','DAY'),
    ('03-150','Test Equipment','Equipment','DAY'),
    ('03-200','Tool Allowance','Equipment','HR'),
    ('03-300','Vehicles & Transportation','Equipment','MO'),
    # Subcontract
    ('04-100','Demo / Rough-In Subcontract','Subcontract','LS'),
    ('04-200','Low Voltage Subcontract','Subcontract','LS'),
    ('04-300','Fire Alarm Subcontract','Subcontract','LS'),
    ('04-400','Data Center Infra Subcontract','Subcontract','LS'),
    ('04-500','Solar Subcontract','Subcontract','LS'),
    # Overhead
    ('05-100','Project Management','Overhead','HR'),
    ('05-110','Engineering','Overhead','HR'),
    ('05-120','Estimating','Overhead','HR'),
    ('05-200','Safety','Overhead','HR'),
    ('05-300','Insurance','Overhead','MO'),
    ('05-310','Bonding','Overhead','PCT'),
    ('05-400','Temporary Power','Overhead','MO'),
    ('05-410','Temporary Lighting','Overhead','MO'),
    ('05-500','Shipping & Freight','Overhead','LS'),
    ('05-600','Permits & Fees','Overhead','LS'),
    ('05-700','Site Trailer','Overhead','MO'),
    ('05-800','Small Tools & Consumables','Overhead','PCT'),
]
N_CC = len(COST_CODES)

MAT_CATS = [
    ('Conduit Systems', None), ('Wire & Cable', None), ('Wiring Devices', None),
    ('Distribution Equipment', None), ('Lighting', None), ('Fire Alarm', None),
    ('Low Voltage / Data', None), ('Grounding', None), ('Raceways', None),
    ('Fittings & Hardware', None), ('Safety Equipment', None),
    ('Consumables', None), ('Test Equipment', None), ('Prefab Components', None),
    ('Renewable Energy', None),
    # Children (indices added dynamically)
    ('EMT Conduit', 1), ('RMC Conduit', 1), ('PVC Conduit', 1), ('Flexible Conduit', 1),
    ('THHN Wire', 2), ('MC Cable', 2), ('SER Cable', 2), ('Low Voltage Cable', 2),
    ('Panel Boards', 4), ('Switchgear', 4), ('Transformers', 4), ('Motor Control', 4),
    ('LED Fixtures', 5), ('Emergency Lighting', 5), ('Exit Signs', 5),
    ('Data Cabling', 7), ('Data Racks & PDU', 7),
    ('Grounding Hardware', 8), ('Cable Tray', 9), ('Conduit Fittings', 10),
]

INDUSTRIES = ['Data Center', 'Healthcare', 'Commercial Office', 'Renewable Energy',
              'Education', 'Government', 'Manufacturing', 'Semiconductor',
              'Transportation', 'Hospitality', 'Retail', 'Multi-Family Residential']

PROJECT_TYPES = INDUSTRIES

CLIENT_NAMES = [
    'Equinix Inc.', 'Digital Realty Trust', 'Google LLC', 'Meta Platforms',
    'Amazon Web Services', 'Microsoft Azure', 'Sutter Health', 'Kaiser Permanente',
    'HCA Healthcare', 'CommonSpirit Health', 'Stanford Health Care',
    'CBRE Group', 'JLL', 'Skanska USA', 'Turner Construction',
    'Hensel Phelps', 'Mortenson Construction', 'DPR Construction',
    'Tesla Inc.', 'Applied Materials', 'Intel Corporation', 'NVIDIA Corporation',
    'Lam Research', 'TSMC Arizona', 'Samsung Semiconductor',
    'City of San Jose', 'City of Austin', 'Virginia DOT', 'US Army Corps',
    'Los Angeles Unified School District', 'UC San Diego', 'Stanford University',
    'Marriott International', 'Hilton Worldwide', 'MGM Resorts',
    'SunPower Corporation', 'NextEra Energy', 'First Solar',
    'Southwest Airlines', 'Dallas Fort Worth Airport', 'Port of Seattle',
    'Target Corporation', 'Amazon Fulfillment', 'FedEx Ground',
    'Ford Motor Company', 'General Motors', 'Boston Scientific',
    'Abbott Laboratories', 'Medtronic', 'Thermo Fisher Scientific',
    'Palantir Technologies', 'Oracle Corporation', 'Salesforce',
    'Nike Inc.', 'Home Depot', 'Costco Wholesale', 'Whole Foods Market',
    'Chevron Corporation', 'ExxonMobil', 'Occidental Petroleum',
    'T-Mobile USA', 'AT&T Inc.', 'Verizon Communications',
]
assert len(CLIENT_NAMES) >= 60

FIRST_NAMES_M = ['James','John','Robert','Michael','William','David','Richard','Joseph',
                 'Thomas','Charles','Christopher','Daniel','Matthew','Anthony','Mark',
                 'Donald','Steven','Paul','Andrew','Joshua','Kenneth','Kevin','Brian',
                 'George','Timothy','Ronald','Edward','Jason','Jeffrey','Ryan',
                 'Jacob','Gary','Nicholas','Eric','Jonathan','Stephen','Larry',
                 'Justin','Scott','Brandon','Benjamin','Samuel','Raymond','Gregory',
                 'Frank','Patrick','Alexander','Jack','Dennis','Jerry','Tyler','Aaron']
FIRST_NAMES_F = ['Mary','Patricia','Jennifer','Linda','Barbara','Elizabeth','Susan',
                 'Jessica','Sarah','Karen','Lisa','Nancy','Betty','Margaret','Sandra',
                 'Ashley','Dorothy','Kimberly','Emily','Donna','Michelle','Carol',
                 'Amanda','Melissa','Deborah','Stephanie','Rebecca','Sharon','Laura',
                 'Cynthia','Kathleen','Amy','Angela','Shirley','Anna','Brenda',
                 'Pamela','Emma','Nicole','Helen','Samantha','Katherine','Christine',
                 'Debra','Rachel','Carolyn','Janet','Catherine','Maria','Heather']
LAST_NAMES = ['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis',
              'Rodriguez','Martinez','Hernandez','Lopez','Gonzalez','Wilson','Anderson',
              'Thomas','Taylor','Moore','Jackson','Martin','Lee','Perez','Thompson',
              'White','Harris','Sanchez','Clark','Ramirez','Lewis','Robinson',
              'Walker','Young','Allen','King','Wright','Scott','Torres','Nguyen',
              'Hill','Flores','Green','Adams','Nelson','Baker','Hall','Rivera',
              'Campbell','Mitchell','Carter','Roberts','Phillips','Evans','Turner',
              'Parker','Collins','Edwards','Stewart','Flores','Morris','Nguyen','Murphy',
              'Cook','Rogers','Morgan','Peterson','Cooper','Reed','Bailey','Bell',
              'Gomez','Kelly','Howard','Ward','Cox','Diaz','Richardson','Wood',
              'Watson','Brooks','Bennett','Gray','James','Reyes','Hughes','Price']

ROLES = [
    ('Apprentice Electrician', 'Field', 'Inside Wireman', 28.50, 'Hourly'),
    ('Journeyman Electrician', 'Field', 'Inside Wireman', 42.75, 'Hourly'),
    ('Master Electrician', 'Field', 'Inside Wireman', 52.50, 'Hourly'),
    ('Foreman', 'Field', 'Inside Wireman', 55.00, 'Hourly'),
    ('General Foreman', 'Field', 'Inside Wireman', 62.00, 'Hourly'),
    ('Superintendent', 'Field', None, None, 'Salaried'),
    ('Project Engineer', 'Engineering', None, None, 'Salaried'),
    ('Project Manager', 'Operations', None, None, 'Salaried'),
    ('Senior Project Manager', 'Operations', None, None, 'Salaried'),
    ('Estimator', 'Estimating', None, None, 'Salaried'),
    ('Safety Manager', 'Safety', None, None, 'Salaried'),
    ('Safety Coordinator', 'Safety', None, None, 'Salaried'),
    ('BIM Coordinator', 'Engineering', None, None, 'Salaried'),
    ('Prefab Manager', 'Engineering', None, None, 'Salaried'),
    ('Apprentice Electrician', 'Field', 'Low Voltage', 26.00, 'Hourly'),
    ('Journeyman Electrician', 'Field', 'Low Voltage', 40.00, 'Hourly'),
    ('Journeyman Electrician', 'Field', 'Instrumentation', 44.00, 'Hourly'),
    ('Field Engineer', 'Engineering', None, None, 'Salaried'),
    ('Warehouse Manager', 'Operations', None, None, 'Salaried'),
    ('HR Manager', 'HR', None, None, 'Salaried'),
]
SALARIES = {
    'Superintendent': (110000, 145000),
    'Project Engineer': (75000, 95000),
    'Project Manager': (95000, 130000),
    'Senior Project Manager': (125000, 165000),
    'Estimator': (80000, 115000),
    'Safety Manager': (85000, 115000),
    'Safety Coordinator': (65000, 85000),
    'BIM Coordinator': (75000, 95000),
    'Prefab Manager': (85000, 110000),
    'Field Engineer': (70000, 90000),
    'Warehouse Manager': (65000, 85000),
    'HR Manager': (70000, 95000),
}
UNION_LOCALS = ['IBEW Local 6','IBEW Local 11','IBEW Local 46','IBEW Local 68',
                'IBEW Local 100','IBEW Local 130','IBEW Local 150','IBEW Local 292',
                'IBEW Local 357','IBEW Local 520','IBEW Local 569','IBEW Local 683']

EQ_TYPES = [
    ('Scissor Lift', ['Genie','JLG','Skyjack'], ['GS-3232','GS-4047','3246','3369']),
    ('Boom Lift', ['Genie','JLG'], ['Z-45/25','Z-60/37','S-40','450AJ']),
    ('Fork Lift', ['Toyota','Crown','Hyster'], ['8FGU25','FC4500','H50FT']),
    ('Cable Pulling Machine', ['Greenlee','Southwire'], ['6800','DCP-400','Maxis 6000']),
    ('Conduit Bender', ['Greenlee','Ridgid'], ['881','555','1818']),
    ('Wire Stripper/Cutter', ['Greenlee','Ideal'], ['45-1631','45-7416']),
    ('Megohmmeter', ['Fluke','Megger'], ['1508','MIT400','MIT510']),
    ('Clamp Meter', ['Fluke','Klein Tools'], ['376','902']),
    ('Phase Rotation Meter', ['Fluke','Extech'], ['9040','MA440']),
    ('Power Quality Analyzer', ['Fluke','AEMC'], ['435-II','Model 8336']),
    ('Pickup Truck', ['Ford','Chevy','Ram'], ['F-150','Silverado 1500','1500']),
    ('Cargo Van', ['Ford','Mercedes','Ram'], ['Transit 250','Sprinter','ProMaster']),
    ('Flatbed Trailer', ['PJ Trailers','Big Tex'], ['22LB','22GN']),
    ('Portable Generator', ['Generac','Honda'], ['GP17500E','EB10000']),
    ('Thermal Imager', ['Fluke','FLIR'], ['Ti450','E75']),
]

PROJECT_NAMES_SUFFIXES = [
    'Data Center Expansion', 'MEP Fit-Out', 'Electrical Upgrade',
    'New Construction — Electrical', 'Infrastructure Modernization',
    'Campus Electrical', 'Distribution Upgrade', 'Renewable Energy Install',
    'Solar + Storage System', 'Healthcare Facility Electrical',
    'Laboratory Electrical Systems', 'Mission Critical Power',
    'Switchgear Replacement', 'Lighting & Power Renovation',
    'Cleanroom Electrical', 'Parking Structure Lighting',
    'Emergency Power Systems', 'EV Charging Infrastructure',
    'Substation Tie-In', 'High Bay Lighting Retrofit',
]

PHASES = ['Underground', 'Rough-In', 'Above Ceiling', 'Finish', 'Startup & Testing', 'Closeout']
ACTIVITY_NAMES = {
    'Underground': ['Trench & Conduit Install', 'Pull-Box Installation', 'Underground Stub-Ups',
                    'Ground Grid Installation', 'Concrete Encased Conduit'],
    'Rough-In': ['EMT Conduit Rough-In', 'Hanger & Strut', 'J-Box & Pull-Box Mounting',
                 'Panel Board Rough-In', 'Wire Pull — Feeders', 'Conduit Sleeve Install'],
    'Above Ceiling': ['Tray & Wireway Install', 'Wire Pull — Branch Circuits',
                      'Above Ceiling Lighting Rough', 'Flex Drop Install',
                      'Transformer Set', 'MCC Rough-In'],
    'Finish': ['Device Install', 'Fixture Hang & Connect', 'Panel Termination',
               'Trim Out — Receptacles & Switches', 'Exit/Emerg Lighting Install',
               'Fire Alarm Device Install', 'Low Voltage Termination'],
    'Startup & Testing': ['Megger Testing', 'IR Thermography', 'Load Balancing',
                         'Arc Flash Study', 'Breaker Coordination Test',
                         'ATS Functional Test', 'UPS Startup'],
    'Closeout': ['Punchlist Completion', 'As-Built Markup', 'O&M Manuals',
                 'Spare Parts Delivery', 'Final Inspection Prep'],
}

MATERIAL_LIST = [
    # Conduit (category_id 1 — EMT Conduit)
    *[(f'EMT-{d}-10', f'{d}" EMT Conduit 10ft', 16, 'Raco/Allied', 'LF',
       rf(0.80, 6.50), ri(3,7)) for d in ['1/2','3/4','1','1-1/4','1-1/2','2','2-1/2','3','3-1/2','4']],
    *[(f'RMC-{d}-10', f'{d}" RMC Conduit 10ft', 17, 'Allied Tube', 'LF',
       rf(1.20, 18.00), ri(5,14)) for d in ['1/2','3/4','1','1-1/4','1-1/2','2','2-1/2','3','4']],
    *[(f'PVC-{d}-10', f'{d}" Schedule 40 PVC Conduit 10ft', 18, 'Cantex', 'LF',
       rf(0.50, 4.20), ri(3,7)) for d in ['1/2','3/4','1','1-1/4','1-1/2','2','2-1/2','3','4','6']],
    *[(f'FLX-{d}', f'{d}" Liquidtight Flex Conduit', 19, 'Anaconda/Carflex', 'LF',
       rf(0.60, 5.50), ri(2,5)) for d in ['1/2','3/4','1','1-1/4','1-1/2','2']],
    # Wire (category 20 — THHN)
    *[(f'THN-{g}', f'THHN Wire #{g} AWG Stranded 500ft', 20, 'Southwire', 'LF',
       rf(0.08, 4.50), ri(3,7)) for g in ['14','12','10','8','6','4','3','2','1','1/0','2/0','3/0','4/0']],
    *[(f'THN-500K', 'THHN Wire 500 kcmil Stranded', 20, 'Southwire', 'LF', rf(8, 18), ri(7,14))],
    *[(f'THN-750K', 'THHN Wire 750 kcmil Stranded', 20, 'Southwire', 'LF', rf(12, 25), ri(7,14))],
    *[(f'MC-{g}-3C', f'MC Cable #{g} AWG 3-Conductor', 21, 'Southwire', 'LF',
       rf(0.80, 8.00), ri(3,7)) for g in ['12','10','8','6','4','2']],
    # Wiring Devices
    *[(f'RECEP-{c}', f'{a} Duplex Receptacle {b}', 22, 'Leviton', 'EA',
       rf(2.5, 18), ri(1,3)) for c,(a,b) in enumerate([
        ('15A 125V Standard',''), ('20A 125V Standard',''), ('15A GFCI',''),
        ('20A GFCI',''), ('20A 250V',''), ('30A 125/250V',''),
        ('USB-A/C 15A',''), ('AFCI Combo',''), ('Hospital Grade 20A',''),
        ('Tamper Resistant 15A',''), ('Weatherproof 20A',''), ('Isolated Ground 20A','')
    ])],
    *[(f'SW-{c}', f'{a}', 22, 'Legrand', 'EA', rf(3, 22), ri(1,3)) for c,a in enumerate([
        '15A Single Pole Switch', '20A Single Pole Switch', '15A 3-Way Switch',
        '20A 3-Way Switch', '15A 4-Way Switch', 'Dimmer 600W', 'Occupancy Sensor Switch',
        'Vacancy Sensor Switch', 'Timer Switch 24Hr',
    ])],
    # Distribution Equipment
    ('PNL-100A-12', 'Load Center 100A 12-Space Main Breaker', 23, 'Square D', 'EA', rf(180,280), ri(7,21)),
    ('PNL-200A-24', 'Load Center 200A 24-Space Main Breaker', 23, 'Square D', 'EA', rf(280,420), ri(7,21)),
    ('PNL-400A-42', 'Distribution Panel 400A 42-Space MLO', 23, 'Eaton', 'EA', rf(680,1100), ri(14,28)),
    ('PNL-800A-42', 'Panelboard 800A 42-Space Main Breaker', 23, 'GE/ABB', 'EA', rf(1800,3200), ri(14,35)),
    ('PNL-1200A-42','Panelboard 1200A 42-Ckt', 23, 'Eaton', 'EA', rf(3200,5500), ri(21,42)),
    ('SWG-800A-3P', 'Switchboard 800A 3-Phase', 24, 'Square D', 'EA', rf(8000,16000), ri(28,56)),
    ('SWG-2000A-3P','Switchboard 2000A 3-Phase', 24, 'Square D', 'EA', rf(18000,35000), ri(42,84)),
    ('SWG-4000A-3P','Switchboard 4000A 3-Phase', 24, 'Eaton', 'EA', rf(35000,75000), ri(56,112)),
    ('XFMR-15KVA', 'Transformer 15 kVA 480-208/120V 3PH', 25, 'Eaton/Square D', 'EA', rf(1800,2800), ri(7,21)),
    ('XFMR-30KVA', 'Transformer 30 kVA 480-208/120V 3PH', 25, 'Eaton', 'EA', rf(2800,4200), ri(7,21)),
    ('XFMR-75KVA', 'Transformer 75 kVA 480-208/120V 3PH', 25, 'Eaton', 'EA', rf(5500,8500), ri(14,28)),
    ('XFMR-150KVA','Transformer 150 kVA', 25, 'ABB/Eaton', 'EA', rf(9000,14000), ri(14,28)),
    ('XFMR-300KVA','Transformer 300 kVA', 25, 'ABB', 'EA', rf(16000,26000), ri(21,42)),
    ('MCC-5-480-6', 'Motor Control Center 5-Section 480V 6-Starters', 26, 'Allen-Bradley', 'EA', rf(28000,55000), ri(42,84)),
    ('ATS-100A', 'Automatic Transfer Switch 100A', 23, 'Kohler/ASCO', 'EA', rf(2800,4500), ri(7,21)),
    ('ATS-400A', 'Automatic Transfer Switch 400A', 23, 'ASCO', 'EA', rf(7500,14000), ri(14,42)),
    ('ATS-1200A', 'Automatic Transfer Switch 1200A', 23, 'ASCO', 'EA', rf(22000,40000), ri(21,56)),
    # Lighting
    ('LED-2X4-40W', '2x4 LED Troffer 40W 5000K', 27, 'Acuity/Lithonia', 'EA', rf(45,95), ri(1,3)),
    ('LED-2X2-22W', '2x2 LED Troffer 22W 4000K', 27, 'Acuity/Lithonia', 'EA', rf(55,110), ri(1,3)),
    ('LED-HBAY-100W','LED High Bay 100W', 27, 'Dialight/Lithonia', 'EA', rf(85,180), ri(1,5)),
    ('LED-HBAY-150W','LED High Bay 150W', 27, 'Dialight', 'EA', rf(120,220), ri(1,5)),
    ('LED-WALL-26W','LED Wall Pack 26W', 27, 'Lithonia', 'EA', rf(65,130), ri(1,3)),
    ('LED-CAN-6IN','6" LED Recessed Downlight 15W', 27, 'Halo/Juno', 'EA', rf(28,65), ri(1,2)),
    ('EMG-LGT-1400','Emergency Inverter Light 1400 Lm', 28, 'Lithonia', 'EA', rf(95,185), ri(1,3)),
    ('EXIT-LED-RG', 'LED Exit Sign Red/Green', 28, 'Dual-Lite', 'EA', rf(35,75), ri(1,2)),
    # Fire Alarm
    ('FA-SMKDET', 'Addressable Smoke Detector', 29, 'Notifier/EST', 'EA', rf(42,88), ri(1,2)),
    ('FA-PULLSTN', 'Addressable Manual Pull Station', 29, 'Notifier', 'EA', rf(55,100), ri(1,3)),
    ('FA-HORNSTR', 'Addressable Horn/Strobe', 29, 'System Sensor', 'EA', rf(38,80), ri(1,2)),
    ('FA-PANEL-250','Fire Alarm Control Panel 250-Point', 30, 'Notifier NFS-250', 'EA', rf(3500,6500), ri(14,28)),
    ('FA-PANEL-640','Fire Alarm Control Panel 640-Point', 30, 'Notifier NFS-640', 'EA', rf(8000,14000), ri(21,42)),
    # Low Voltage / Data
    ('CAT6-FT4', 'Cat6 UTP Cable 1000ft CMR Rated', 31, 'Belden/CommScope', 'LF', rf(0.08,0.18), ri(3,7)),
    ('CAT6A-FT4','Cat6A UTP Cable 1000ft CMR', 31, 'CommScope', 'LF', rf(0.14,0.28), ri(3,7)),
    ('FBR-SM-6ST','Single-Mode Fiber 6-Strand OFNR', 31, 'Corning', 'LF', rf(0.22,0.55), ri(3,7)),
    ('FBR-MM-12ST','Multi-Mode Fiber 12-Strand OFNR', 31, 'Corning', 'LF', rf(0.30,0.70), ri(3,7)),
    ('RACK-42U', 'Server Rack 42U Open Frame', 32, 'Chatsworth/Panduit', 'EA', rf(380,750), ri(7,21)),
    ('PDU-30A-3PH','PDU 30A 3-Phase Metered', 32, 'Vertiv/APC', 'EA', rf(850,1800), ri(7,21)),
    # Grounding
    ('GND-ROD-58', 'Copper Ground Rod 5/8" x 10ft', 33, 'Burndy', 'EA', rf(18,38), ri(1,3)),
    ('GND-WIRE-2', 'Bare Copper Ground Wire #2 AWG', 33, 'Southwire', 'LF', rf(0.65,1.20), ri(3,7)),
    ('GND-LUG-2/0','Ground Lug 2/0 AWG', 33, 'Burndy', 'EA', rf(4.50,9.00), ri(1,2)),
    # Cable Tray
    ('TRAY-4W-6H', 'Ladder Cable Tray 4"W 6"H 10ft', 34, 'Eaton/B-Line', 'LF', rf(18,45), ri(3,7)),
    ('TRAY-12W-6H','Ladder Cable Tray 12"W 6"H 10ft', 34, 'Eaton', 'LF', rf(35,75), ri(3,7)),
    ('TRAY-24W-6H','Ladder Cable Tray 24"W 6"H 10ft', 34, 'Eaton', 'LF', rf(55,120), ri(5,10)),
    # Fittings misc
    *[(f'FTG-{c}', desc, 35, 'Raco/Thomas & Betts', 'EA', rf(0.45, 12), ri(1,3)) for c,desc in enumerate([
        'EMT 1/2" Set-Screw Coupling', 'EMT 3/4" Set-Screw Coupling',
        'EMT 1" Set-Screw Connector', 'EMT 2" Compression Coupling',
        'LB Conduit Body 1"', 'C Conduit Body 1-1/2"', 'T Conduit Body 2"',
        '3/4" to 1/2" Reducer Bushing', '2" Sealing Fitting',
        '1" PVC Glue-On Bell End', 'EMT 1" Compression Connector 90deg',
        'Set Screw Coupling 4"', 'Insulated Grounding Bushing 2"',
    ])],
]

VENDOR_NAMES = [
    # Material suppliers
    'Rexel USA', 'Wesco International', 'Graybar Electric', 'Anixter',
    'Sonepar USA', 'Crescent Electric Supply', 'Border States Electric',
    'Consolidated Electrical Distributors', 'Eaton Electrical Distribution',
    'HD Supply Power Solutions', 'Allied Electronics', 'McNaughton-McKay',
    'Mayer Electric Supply', 'Turtle & Hughes', 'Shealy Electrical Wholesalers',
    'Vallen Distribution', 'Kendall Electric', 'Codale Electric Supply',
    'Platt Electric Supply', 'Revere Electric Supply',
    # Equipment rental
    'United Rentals', 'Sunbelt Rentals', 'BlueLine Rental',
    'H&E Equipment Services', 'Nesco Rentals',
    # Subcontractors
    'Apex Fire Protection Systems', 'SafeGuard Fire Alarm Services',
    'DataPoint Structured Cabling', 'NetWork Low Voltage Solutions',
    'Precision Instrumentation Services', 'Control Systems Integrators Inc.',
    'Delta Mechanical Contractors', 'Summit HVAC Services',
    'Allied Fiber Optics', 'Pacific Rim Communications',
    'Ironclad Security Systems', 'Guardian Access Control',
    'SunTech Solar Services', 'Greenfield Renewable Solutions',
    'Peak Demolition & Abatement', 'Clearwater Concrete Works',
    'Rocky Mountain Grounding Specialists', 'Shore Power Systems',
    'Harbor Switchgear Services', 'Continental Test & Balance',
    # Maintenance vendors
    'Southwest Lift Services', 'National Lift & Equipment',
    'Calibration Lab Services', 'FleetPros Vehicle Maintenance',
    'Greenlee Service & Repair',
]

SAFETY_CERT_TYPES = [
    ('OSHA 10 — Construction', 'OSHA', 'OSHA', 3, 365*3),
    ('OSHA 30 — Construction', 'OSHA', 'OSHA', 1, 365*5),
    ('NFPA 70E — Arc Flash Safety', 'Safety', 'NFPA', 0.4, 365*3),
    ('First Aid / CPR / AED', 'Safety', 'Red Cross', 0.8, 365*2),
    ('Aerial Work Platform Operator', 'Equipment', 'IPAF', 0.6, 365*2),
    ('Forklift Operator Certification', 'Equipment', 'OSHA', 0.4, 365*3),
    ('Fall Protection Competent Person', 'Safety', 'OSHA', 0.5, 365*3),
    ('Confined Space Entry', 'Safety', 'OSHA', 0.3, 365*3),
    ('Lockout/Tagout Competent Person', 'Safety', 'OSHA', 0.6, 365*2),
    ('Trenching & Excavation Competent Person', 'Safety', 'OSHA', 0.2, 365*3),
    ('Rigging & Signalman Cert', 'Equipment', 'NCCCO', 0.3, 365*5),
    ('Electrician License — Journeyman', 'License', 'State Board', 0.7, 365*4),
    ('Master Electrician License', 'License', 'State Board', 0.25, 365*4),
    ('Scissor Lift Operator', 'Equipment', 'JLG/Genie', 0.7, 365*3),
    ('Boom Lift Operator', 'Equipment', 'JLG/Genie', 0.5, 365*3),
]

INCIDENT_TYPES = [
    ('Near Miss', 0.45, 'Low'),
    ('First Aid', 0.25, 'Low'),
    ('First Aid', 0.10, 'Medium'),
    ('Recordable', 0.08, 'Medium'),
    ('Recordable', 0.06, 'High'),
    ('LTA', 0.04, 'High'),
    ('Property Damage', 0.02, 'Low'),
]
BODY_PARTS = ['Hand/Fingers', 'Foot/Toe', 'Eye', 'Back/Spine', 'Knee', 'Shoulder',
              'Head/Skull', 'Wrist', 'Ankle', 'Neck', 'Elbow', 'Chest']
ROOT_CAUSES = ['Inadequate training', 'Failure to follow procedure', 'Improper PPE',
               'Housekeeping', 'Tool/Equipment defect', 'Environmental conditions',
               'Communication failure', 'Rushing/complacency', 'Fatigue',
               'Inadequate supervision', 'Working at height', 'Pinch point not identified']
CORRECTIVE = ['Retrain employee', 'Conduct toolbox talk', 'Replace equipment',
              'Update procedure / JSA', 'Install additional guarding', 'Improve housekeeping',
              'Increase supervision frequency', 'Conduct near-miss stand-down',
              'Post additional signage', 'Inspect all similar conditions site-wide']

TALK_TOPICS = [
    'Arc Flash and Electrical Safety', 'Lockout/Tagout Procedures', 'Fall Protection 101',
    'Ladder Safety', 'Aerial Work Platform Safety', 'Heat Illness Prevention',
    'Hand & Power Tool Safety', 'Eye Protection', 'Hearing Conservation',
    'Housekeeping & Slip/Trip/Fall', 'Trenching & Excavation Safety',
    'Confined Space Awareness', 'PPE Selection & Care', 'Struck-By Hazards',
    'Caught-In/Between Hazards', 'Fire Prevention on Site', 'Silica Dust Awareness',
    'Emergency Action Plan Review', 'Near Miss Reporting Culture',
    'Rigging & Lifting Safety', 'Material Handling & Back Safety',
    'Electrical Safe Work Practices', 'GFCI Protection', 'Grounding & Bonding',
    'Working in Energized Areas', 'Scaffolding Safety', 'Winter Weather Safety',
    'Heat Stress Management', 'Chemical Safety & SDS', 'Drug & Alcohol Policy Review',
]

INSPECTION_TYPES = [
    'Rough-In Inspection', 'Underground Inspection', 'Above Ceiling Inspection',
    'Service & Feeder Inspection', 'Low Voltage Inspection', 'Final Electrical Inspection',
    'AHJ Walk-Through', 'Owner Milestone Inspection', 'Fire Alarm Final',
    'NFPA 70B Equipment Inspection', 'UPS & Generator Inspection', 'Pre-Energization',
    'Arc Flash Study Verification', 'IR Thermography', 'Megger / Insulation Test',
]

ASSEMBLY_TYPES = ['Panel Assembly', 'Conduit Kit', 'Device Package', 'Wire Harness',
                  'Lighting Control Panel', 'Motor Starter Package', 'Distribution Kit',
                  'Junction Box Assembly', 'Header Assembly', 'Raceway Kit']

DOC_TYPES = ['As-Built Drawing', 'O&M Manual', 'Test & Commissioning Report',
             'Certificate of Substantial Completion', 'Certificate of Final Completion',
             'Permit Card', 'Inspection Report', 'Arc Flash Study', 'Load Schedule',
             'Short Circuit Study', 'Spare Parts List', 'Warranty Certificate',
             'Training Record', 'Equipment Submittal']

WARRANTY_TYPES = ['Equipment Manufacturer', 'Labor Warranty', 'System Warranty',
                  'Material Warranty', 'Subcontractor Warranty']

DELAY_REASONS = ['Material delay', 'Drawing not released', 'Access not available',
                 'Other trade conflict', 'Equipment breakdown', 'Weather',
                 'RFI pending', 'Manpower shortage', 'Change in scope',
                 'Owner delay', 'Inspection hold']

WEATHER = ['Clear', 'Cloudy', 'Windy', 'Light Rain', 'Hot (>95°F)', 'Cold (<35°F)']

PUNCHLIST_AREAS = ['Level B1 — Electrical Room', 'Level 1 — Lobby', 'Level 1 — Office',
                   'Level 2 — Server Room', 'Level 2 — Office', 'Roof — Equipment',
                   'Exterior — Parking', 'Loading Dock', 'Utility Corridor',
                   'Mechanical Room', 'Generator Room', 'Main Electrical Room',
                   'Low Voltage Room', 'Conference Rooms', 'Break Room', 'Restrooms']

PUNCHLIST_DESCS = [
    'Receptacle face missing, replace cover plate',
    'Conduit fitting not secured to wall',
    'Panel directory not complete',
    'Light fixture flickering, ballast/driver replacement needed',
    'GFCI outlet does not reset properly',
    'Missing knockout seal on panel box',
    'Wire nuts exposed, require enclosure',
    'Label missing on circuit breaker',
    'Junction box cover not fastened',
    'Ground wire not terminated',
    'Conduit penetration not sealed (firestop missing)',
    'Damaged conduit — replace section',
    'Device plate not flush with wall',
    'Exit sign battery test failed',
    'Emergency light duration test failed — replace battery',
    'Smoke detector not reporting to panel',
    'Horn/strobe device not functioning',
    'Low voltage cable not dressed/tied',
    'Cable tray cover missing in corridor',
    'Transformer hum excessive — inspect mount',
    'Arc flash label missing on panel',
    'Equipment grounding conductor loose',
    'Motor nameplate data not recorded',
    'As-built markup not complete for this area',
    'Circuit breaker trips under load — investigate',
]

RFI_SUBJECTS = [
    'Confirm conduit routing at Grid C-5 (conflict with HVAC duct)',
    'Clarify lighting control zone boundary on Level 3',
    'Emergency generator feeder size per NEC 700.4',
    'Panel schedule discrepancy — drawing vs spec',
    'Confirm transformer pad dimensions and anchor bolt pattern',
    'Grounding electrode conductor routing to water service',
    'Motor control center bus rating confirmation',
    'Fire alarm device locations in stairwell A',
    'Lighting fixture type substitution request',
    'Underground conduit depth at parking area',
    'MCC disconnect handle configuration',
    'Electrical room clearance per NEC 110.26',
    'ATS paralleling scheme verification',
    'Data center critical load panel location change',
    'Exit sign mounting height confirmation',
    'GFCI protection requirement in mechanical room',
    'Cable tray fill calculation approval',
    'Low voltage raceway color coding standard',
    'Photovoltaic disconnecting means location',
    'Spec section 26 00 00 — substitution approval request',
]

SUBMITTAL_SPECS = [
    '26 05 19 — Low-Voltage Electrical Power Conductors & Cables',
    '26 05 33 — Raceways and Boxes for Electrical Systems',
    '26 05 26 — Grounding and Bonding for Electrical Systems',
    '26 09 23 — Lighting Control Devices',
    '26 12 16 — Dry-Type Transformers',
    '26 22 13 — Low-Voltage Distribution Transformers',
    '26 24 16 — Panelboards',
    '26 24 19 — Motor-Control Centers',
    '26 27 26 — Wiring Devices',
    '26 32 13 — Engine Generators',
    '26 33 53 — Static Uninterruptible Power Supplies',
    '26 36 23 — Automatic Transfer Switches',
    '26 41 13 — Lightning Protection for Structures',
    '26 50 00 — Lighting',
    '26 51 00 — Interior Lighting',
    '26 56 00 — Exterior Lighting',
    '28 31 11 — Digital Addressable Fire Alarm',
    '27 10 00 — Structured Cabling',
    '27 13 00 — Communications Backbone Cabling',
    '27 15 00 — Communications Horizontal Cabling',
]

print("Data structures loaded. Generating SQL...")

# ═══════════════════════════════════════════════════════════════════════════
# GENERATE SQL
# ═══════════════════════════════════════════════════════════════════════════

e("-- ============================================================")
e("-- ROSENDIN ELECTRIC — POSTGRESQL SEED DATA")
e("-- Auto-generated realistic dataset")
e("-- ============================================================")
e("")
e("BEGIN;")
e("")

# ─── 1. REGIONS ─────────────────────────────────────────────────────────────
e("-- ── 1. REGIONS ───────────────────────────────────────────────")
region_rows = []
for i,(code,name,city,state,tz) in enumerate(REGIONS, 1):
    region_rows.append((q(code), q(name), q(city), q(state), q('USA'), q(tz), 'TRUE'))
ins('regions', ['region_code','region_name','city','state','country','timezone','is_active'], region_rows)
region_ids = list(range(1, N_REGIONS+1))

# ─── 2. COST CODES ──────────────────────────────────────────────────────────
e("-- ── 2. COST CODES ─────────────────────────────────────────────")
cc_rows = []
for code,desc,cat,uom in COST_CODES:
    cc_rows.append((q(code), q(desc), q(cat), q(uom), 'TRUE'))
ins('cost_codes', ['code','description','category','unit_of_measure','is_active'], cc_rows)
cc_ids = list(range(1, N_CC+1))
labor_cc_ids = [i+1 for i,(_,_,cat,_) in enumerate(COST_CODES) if cat=='Labor']
material_cc_ids = [i+1 for i,(_,_,cat,_) in enumerate(COST_CODES) if cat=='Material']
equip_cc_ids = [i+1 for i,(_,_,cat,_) in enumerate(COST_CODES) if cat=='Equipment']
sub_cc_ids = [i+1 for i,(_,_,cat,_) in enumerate(COST_CODES) if cat=='Subcontract']
oh_cc_ids = [i+1 for i,(_,_,cat,_) in enumerate(COST_CODES) if cat=='Overhead']

# ─── 3. MATERIAL CATEGORIES ─────────────────────────────────────────────────
e("-- ── 3. MATERIAL CATEGORIES ────────────────────────────────────")
mc_rows = []
# First pass: top-level categories (parent=None)
top_level = [row for row in MAT_CATS if row[1] is None]
child_cats = [row for row in MAT_CATS if row[1] is not None]
for name,_ in top_level:
    mc_rows.append((q(name), q(f'{name} materials and components'), 'NULL'))
ins('material_categories', ['category_name','description','parent_category_id'], mc_rows)
# Second pass: child categories
mc2_rows = []
for name,parent_idx in child_cats:
    mc2_rows.append((q(name), q(f'{name} items'), str(parent_idx)))
ins('material_categories', ['category_name','description','parent_category_id'], mc2_rows)
N_CATS = len(top_level) + len(child_cats)

# ─── 4. CLIENTS ─────────────────────────────────────────────────────────────
e("-- ── 4. CLIENTS ────────────────────────────────────────────────")
client_rows = []
NUM_CLIENTS = 60
client_region_map = {}
for i in range(NUM_CLIENTS):
    name = CLIENT_NAMES[i]
    ind = rc(INDUSTRIES)
    fn = rc(FIRST_NAMES_M + FIRST_NAMES_F)
    ln = rc(LAST_NAMES)
    dom = name.lower().replace(' ','').replace('.','').replace(',','')[:12]
    email = f"{fn.lower()}.{ln.lower()}@{dom}.com"
    phone = f"({ri(201,999)}) {ri(200,999)}-{ri(1000,9999)}"
    states = [r[3] for r in REGIONS]
    state = rc(states)
    city_match = [r[2] for r in REGIONS if r[3]==state]
    city = rc(city_match) if city_match else rc([r[2] for r in REGIONS])
    addr = f"{ri(100,9999)} {rc(['Innovation','Commerce','Industrial','Corporate','Business','Tech','Park'])} {rc(['Dr','Blvd','Ave','Way','Pkwy','Ct'])}"
    rid = rc(region_ids)
    client_region_map[i+1] = rid
    client_rows.append((
        q(name), q(ind), q(f"{fn} {ln}"), q(email), q(phone),
        q(f"{addr}, {city}, {state}"), q(city), q(state), str(rid), 'TRUE'
    ))
ins('clients', ['client_name','industry','contact_name','contact_email','contact_phone',
                'address','city','state','region_id','is_active'], client_rows)
client_ids = list(range(1, NUM_CLIENTS+1))

# ─── 5. VENDORS ─────────────────────────────────────────────────────────────
e("-- ── 5. VENDORS ────────────────────────────────────────────────")
NUM_VENDORS = len(VENDOR_NAMES)
vendor_types = (
    ['Material Supplier']*20 + ['Equipment Rental']*5 +
    ['Subcontractor']*20 + ['Maintenance']*5
)
trade_map = {
    'Apex Fire Protection Systems': 'Fire Protection',
    'SafeGuard Fire Alarm Services': 'Fire Alarm',
    'DataPoint Structured Cabling': 'Low Voltage',
    'NetWork Low Voltage Solutions': 'Low Voltage',
    'Precision Instrumentation Services': 'Instrumentation',
    'Control Systems Integrators Inc.': 'Controls',
    'Delta Mechanical Contractors': 'Mechanical',
    'Summit HVAC Services': 'HVAC',
    'Allied Fiber Optics': 'Low Voltage',
    'Pacific Rim Communications': 'Low Voltage',
    'Ironclad Security Systems': 'Security',
    'Guardian Access Control': 'Access Control',
    'SunTech Solar Services': 'Solar',
    'Greenfield Renewable Solutions': 'Solar/Wind',
    'Peak Demolition & Abatement': 'Demolition',
    'Clearwater Concrete Works': 'Civil',
    'Rocky Mountain Grounding Specialists': 'Specialty Electrical',
    'Shore Power Systems': 'Specialty Electrical',
    'Harbor Switchgear Services': 'Switchgear',
    'Continental Test & Balance': 'TAB',
}
vendor_rows = []
for i,vname in enumerate(VENDOR_NAMES):
    vtype = vendor_types[i] if i < len(vendor_types) else rc(['Material Supplier','Subcontractor'])
    trade = trade_map.get(vname, None)
    fn = rc(FIRST_NAMES_M + FIRST_NAMES_F)
    ln = rc(LAST_NAMES)
    dom = vname.lower().replace(' ','').replace('&','').replace('.','')[:14]
    email = f"{fn.lower()}.{ln.lower()}@{dom}.com"
    phone = f"({ri(201,999)}) {ri(200,999)}-{ri(1000,9999)}"
    rid = rc(region_ids)
    region_info = REGIONS[rid-1]
    state = region_info[3]; city = region_info[2]
    addr = f"{ri(100,9999)} {rc(['Supply','Industrial','Commerce','Trade'])} {rc(['Dr','Blvd','Way','Ave'])}"
    ins_exp = rd('2025-01-01','2027-12-31')
    ins_amt = rc([1000000, 2000000, 5000000]) if vtype in ['Subcontractor','Material Supplier'] else 500000
    rating = rf(3.0, 5.0, 1)
    vendor_rows.append((
        q(vname), q(vtype), q(trade),
        q(f"{fn} {ln}"), q(email), q(phone),
        q(f"{addr}, {city}, {state}"), q(city), q(state), str(rid),
        dt(ins_exp), n(ins_amt), 'TRUE', n(rating, 1), 'TRUE'
    ))
ins('vendors', ['vendor_name','vendor_type','trade_specialty','contact_name','contact_email',
                'contact_phone','address','city','state','region_id','insurance_expiry',
                'insurance_amount','is_approved','performance_rating','is_active'], vendor_rows)
vendor_ids = list(range(1, NUM_VENDORS+1))
subcontractor_vendor_ids = list(range(26, 46))  # Subcontractors in our list
material_vendor_ids = list(range(1, 21))
equip_vendor_ids = list(range(21, 26))

# ─── 6. EMPLOYEES ───────────────────────────────────────────────────────────
e("-- ── 6. EMPLOYEES ──────────────────────────────────────────────")
NUM_EMP = 350
emp_data = []
# Role distribution: lots of field workers, some office
role_weights = [20,55,20,12,5,5,4,5,2,3,2,3,2,1,8,10,3,4,2,1]
roles_pool = ROLES * 30  # repeat for sampling
all_first = FIRST_NAMES_M * 6 + FIRST_NAMES_F * 4
emp_number_pool = [f"RE-{str(i).zfill(5)}" for i in range(10001, 10001+NUM_EMP+50)]
random.shuffle(emp_number_pool)

for i in range(NUM_EMP):
    fn = rc(all_first)
    ln = rc(LAST_NAMES)
    role_info = rc(ROLES)
    role,dept,craft,hourly,emp_type = role_info
    rid = rc(region_ids)
    union = rc(UNION_LOCALS) if craft else None
    hire = rd('2010-01-01','2024-06-01')
    is_active = random.random() > 0.08
    term = None
    if not is_active:
        term = rd(hire + timedelta(days=90), date(2024,12,31))
    if emp_type == 'Hourly' and hourly:
        rate = round(hourly + random.gauss(0, 2.5), 2)
        salary_val = None
    else:
        rate = None
        sal_range = SALARIES.get(role, (65000, 100000))
        salary_val = ri(*sal_range)
    num = emp_number_pool[i]
    dom = 'rosendin.com'
    email = f"{fn.lower()}.{ln.lower()}{ri(1,99)}@{dom}"
    phone = f"({ri(201,999)}) {ri(200,999)}-{ri(1000,9999)}"
    emp_data.append({
        'id': i+1, 'num': num, 'fn': fn, 'ln': ln,
        'role': role, 'dept': dept, 'craft': craft,
        'union': union, 'hire': hire, 'term': term,
        'hourly': rate, 'salary': salary_val,
        'emp_type': emp_type, 'rid': rid, 'active': is_active,
        'email': email, 'phone': phone
    })

# First insert without supervisor_id (will update after)
emp_rows = []
for e_ in emp_data:
    emp_rows.append((
        q(e_['num']), q(e_['fn']), q(e_['ln']),
        q(e_['email']), q(e_['phone']),
        q(e_['role']), q(e_['dept']), q(e_['craft']),
        q(e_['union']), dt(e_['hire']), dt(e_['term']),
        n(e_['hourly']) if e_['hourly'] else 'NULL',
        n(e_['salary'],0) if e_['salary'] else 'NULL',
        q(e_['emp_type']), str(e_['rid']),
        'NULL',  # supervisor_id — to be updated
        b(e_['active'])
    ))
ins('employees', ['employee_number','first_name','last_name','email','phone','role',
                  'department','craft_type','union_local','hire_date','termination_date',
                  'hourly_rate','salary','employment_type','region_id','supervisor_id',
                  'is_active'], emp_rows)
emp_ids = [e_['id'] for e_ in emp_data]

# Update supervisors (senior workers supervise junior ones)
senior_ids = [e_['id'] for e_ in emp_data if e_['role'] in
              ('Superintendent','General Foreman','Foreman','Project Manager','Senior Project Manager')]
if not senior_ids: senior_ids = emp_ids[:30]
sup_updates = []
for e_ in emp_data:
    if e_['role'] not in ('Superintendent','Project Manager','Senior Project Manager','HR Manager'):
        boss = rc(senior_ids)
        if boss != e_['id']:
            sup_updates.append(f"UPDATE employees SET supervisor_id = {boss} WHERE employee_id = {e_['id']};")
if sup_updates:
    for chunk_start in range(0, len(sup_updates), 20):
        for s in sup_updates[chunk_start:chunk_start+20]:
            e(s)
    e('')

# Helper role lookups
pm_ids = [e_['id'] for e_ in emp_data if 'Project Manager' in e_['role']]
super_ids = [e_['id'] for e_ in emp_data if 'Superintendent' in e_['role']]
foreman_ids = [e_['id'] for e_ in emp_data if e_['role'] in ('Foreman','General Foreman')]
safety_ids = [e_['id'] for e_ in emp_data if 'Safety' in e_['role']]
field_ids = [e_['id'] for e_ in emp_data if e_['dept']=='Field']
engineer_ids = [e_['id'] for e_ in emp_data if 'Engineer' in e_['role']]
if not pm_ids: pm_ids = emp_ids[:5]
if not super_ids: super_ids = emp_ids[5:10]
if not foreman_ids: foreman_ids = emp_ids[10:30]
if not safety_ids: safety_ids = emp_ids[30:35]
if not field_ids: field_ids = emp_ids[:150]
if not engineer_ids: engineer_ids = emp_ids[30:50]

# ─── 7. PROJECTS ────────────────────────────────────────────────────────────
e("-- ── 7. PROJECTS ───────────────────────────────────────────────")
NUM_PROJ = 60
proj_data = []
statuses = ['Active']*30 + ['Complete']*15 + ['Preconstruction']*8 + ['Closeout']*5 + ['On Hold']*2
proj_number_pool = [f"RSNDN-{str(i).zfill(5)}" for i in range(20001, 20100)]

for i in range(NUM_PROJ):
    ptype = rc(PROJECT_TYPES)
    suffix = rc(PROJECT_NAMES_SUFFIXES)
    cid = rc(client_ids)
    cname = CLIENT_NAMES[cid-1].split()[0]
    pname = f"{cname} {rc(['Phase 1','Phase 2','Building A','Campus','Main','North','South','East','West','']).strip()} {suffix}".replace('  ',' ').strip()
    rid = client_region_map[cid]
    region_info = REGIONS[rid-1]
    state = region_info[3]; city = region_info[2]
    addr = f"{ri(100,9999)} {rc(['Innovation','Enterprise','Commerce','Industrial','Technology'])} {rc(['Dr','Blvd','Ave','Way','Pkwy'])}"
    status = statuses[i]
    val = rf(500000, 150000000, 0)
    sqft = ri(5000, 800000)
    floors = ri(1, 35)
    pm = rc(pm_ids) if pm_ids else None
    sup = rc(super_ids) if super_ids else None
    pstart = rd('2019-01-01','2024-06-01')
    duration_days = ri(90, 900)
    pend = pstart + timedelta(days=duration_days)
    astart = pstart + timedelta(days=ri(0,30)) if status != 'Preconstruction' else None
    aend = None
    if status == 'Complete':
        aend = astart + timedelta(days=duration_days + ri(-30,60)) if astart else None
    proj_data.append({
        'id': i+1, 'num': proj_number_pool[i], 'name': pname, 'type': ptype,
        'cid': cid, 'rid': rid, 'status': status, 'addr': addr, 'city': city,
        'state': state, 'pstart': pstart, 'pend': pend, 'astart': astart,
        'aend': aend, 'val': val, 'sqft': sqft, 'floors': floors,
        'pm': pm, 'sup': sup
    })

proj_rows = []
for p in proj_data:
    proj_rows.append((
        q(p['num']), q(p['name']), q(p['type']), str(p['cid']), str(p['rid']),
        q(p['status']), q(p['addr']), q(p['city']), q(p['state']),
        dt(p['pstart']), dt(p['pend']), dt(p['astart']), dt(p['aend']),
        n(p['val'],2), str(p['sqft']), str(p['floors']),
        str(p['pm']) if p['pm'] else 'NULL',
        str(p['sup']) if p['sup'] else 'NULL'
    ))
ins('projects', ['project_number','project_name','project_type','client_id','region_id',
                 'status','address','city','state','planned_start','planned_end',
                 'actual_start','actual_end','estimated_value','gross_sq_ft','floors',
                 'project_manager_id','superintendent_id'], proj_rows)
proj_ids = [p['id'] for p in proj_data]
active_proj_ids = [p['id'] for p in proj_data if p['status'] in ('Active','Closeout')]

# ─── 8. CONTRACTS ───────────────────────────────────────────────────────────
e("-- ── 8. CONTRACTS ──────────────────────────────────────────────")
ctypes = ['Lump Sum','T&M','GMP','Unit Price','Design-Build']
cstatus = ['Active','Executed','Draft','Closed']
cont_rows = []
cont_num_pool = [f"CONT-{str(i).zfill(6)}" for i in range(100001, 100100)]
for i,p in enumerate(proj_data):
    cval = p['val'] * rf(0.85, 1.10, 4)
    signed = p['pstart'] - timedelta(days=ri(7,60))
    ntp = p['pstart'] + timedelta(days=ri(0,14))
    sc = p['pend'] - timedelta(days=ri(0,30))
    fc = sc + timedelta(days=ri(14,90))
    ret = rc([5.0, 10.0])
    bonded = random.random() > 0.3
    bond_amt = cval * 0.01 if bonded else None
    ins_exp = fc + timedelta(days=ri(0,365))
    cst = 'Closed' if p['status']=='Complete' else ('Active' if p['status'] in ('Active','Closeout') else rc(cstatus))
    cont_rows.append((
        str(p['id']), q(cont_num_pool[i]), q(rc(ctypes)),
        n(cval,2), dt(signed), dt(ntp), dt(sc), dt(fc),
        n(ret,2), b(bonded), n(bond_amt,2) if bond_amt else 'NULL',
        dt(ins_exp), q(cst)
    ))
ins('contracts', ['project_id','contract_number','contract_type','contract_value',
                  'signed_date','notice_to_proceed','substantial_completion',
                  'final_completion','retainage_pct','bonded','bond_amount',
                  'insurance_expiry','status'], cont_rows)
contract_ids = list(range(1, NUM_PROJ+1))

# ─── 9. CHANGE ORDERS ───────────────────────────────────────────────────────
e("-- ── 9. CHANGE ORDERS ──────────────────────────────────────────")
NUM_CO = 320
co_rows = []
co_types = ['Owner Requested','Differing Conditions','Design Error','Scope Expansion',
            'Value Engineering','Force Majeure','Material Escalation']
co_statuses = ['Approved','Approved','Approved','Pending','Rejected','Void']
used_co = {}  # project_id -> next CO number
for i in range(NUM_CO):
    pid = rc(proj_ids)
    used_co[pid] = used_co.get(pid, 0) + 1
    co_num = f"CO-{used_co[pid]:03d}"
    proj = proj_data[pid-1]
    submitted = rd(proj['pstart'] or date(2020,1,1), date(2024,12,31))
    st = rc(co_statuses)
    approved = submitted + timedelta(days=ri(7,45)) if st=='Approved' else None
    amount = round(random.triangular(-5000, 250000, 15000), 2)
    days_added = ri(0,45) if amount > 0 else 0
    approver = rc(pm_ids) if pm_ids else None
    cont_id = pid  # contract_id = project_id in our data
    co_rows.append((
        str(pid), str(cont_id), q(co_num),
        q(f"{rc(co_types)} — {rc(['Electrical scope modification','Material cost increase','Drawing revision','Field condition change'])}"),
        dt(submitted), dt(approved), q(st),
        n(amount,2), str(days_added), q(rc(co_types)),
        str(approver) if approver else 'NULL'
    ))
ins('change_orders', ['project_id','contract_id','co_number','description','submitted_date',
                      'approved_date','status','amount','days_added','co_type','approved_by_id'], co_rows)

# ─── 10. EMPLOYEE CERTIFICATIONS ────────────────────────────────────────────
e("-- ── 10. EMPLOYEE CERTIFICATIONS ──────────────────────────────")
NUM_ECERTS = 420
ecert_rows = []
for _ in range(NUM_ECERTS):
    eid = rc(emp_ids)
    ct_info = rc(SAFETY_CERT_TYPES)
    cname, ctype, issuer, _, valid_days = ct_info
    issue = rd('2018-01-01','2024-01-01')
    expiry = issue + timedelta(days=valid_days)
    cert_num = f"CERT-{ri(100000,999999)}"
    ecert_rows.append((
        str(eid), q(cname), q(ctype), q(issuer),
        dt(issue), dt(expiry), q(cert_num), 'TRUE'
    ))
ins('employee_certifications', ['employee_id','certification_name','cert_type','issuing_body',
                                'issue_date','expiry_date','cert_number','is_active'], ecert_rows)

# ─── 11. CREWS ──────────────────────────────────────────────────────────────
e("-- ── 11. CREWS ─────────────────────────────────────────────────")
NUM_CREWS = 80
crew_data = []
shifts = ['Day','Day','Day','Evening','Night']
crafts = ['Inside Wireman','Inside Wireman','Low Voltage','Instrumentation']
for i in range(NUM_CREWS):
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    fid = rc(foreman_ids) if foreman_ids else rc(emp_ids)
    craft = rc(crafts)
    crew_size = ri(3,12)
    pstart = proj['astart'] or proj['pstart']
    pend = proj['aend'] or proj['pend']
    cstart = rd(pstart, pstart + timedelta(days=60))
    cend = rd(cstart + timedelta(days=30), pend)
    shift = rc(shifts)
    cname = f"Crew {i+1} — {rc(['Alpha','Bravo','Charlie','Delta','Echo','Foxtrot'])} — {craft[:6]}"
    active = proj['status'] in ('Active','Closeout')
    crew_data.append({
        'id': i+1, 'name': cname, 'pid': pid, 'fid': fid,
        'craft': craft, 'size': crew_size, 'start': cstart,
        'end': cend, 'shift': shift, 'active': active
    })
crew_rows = [(q(c['name']), str(c['pid']), str(c['fid']), q(c['craft']),
              str(c['size']), dt(c['start']), dt(c['end']), q(c['shift']), b(c['active']))
             for c in crew_data]
ins('crews', ['crew_name','project_id','foreman_id','craft_type','crew_size',
              'start_date','end_date','shift','is_active'], crew_rows)
crew_ids = [c['id'] for c in crew_data]

# ─── 12. CREW MEMBERS ───────────────────────────────────────────────────────
e("-- ── 12. CREW MEMBERS ──────────────────────────────────────────")
NUM_CMEMBERS = 420
cm_rows = []
cm_seen = set()
attempts = 0
while len(cm_rows) < NUM_CMEMBERS and attempts < 5000:
    attempts += 1
    cid = rc(crew_ids)
    eid = rc(field_ids) if field_ids else rc(emp_ids)
    key = (cid, eid)
    if key in cm_seen: continue
    cm_seen.add(key)
    cr = crew_data[cid-1]
    role = rc(['Journeyman','Journeyman','Apprentice','Apprentice','Foreman'])
    cm_rows.append((str(cid), str(eid), q(role), dt(cr['start']), dt(cr['end'])))
ins('crew_members', ['crew_id','employee_id','role','start_date','end_date'], cm_rows)

# ─── 13. TIMESHEETS ─────────────────────────────────────────────────────────
e("-- ── 13. TIMESHEETS ────────────────────────────────────────────")
NUM_TS = 500
ts_rows = []
ts_seen = set()
ts_attempts = 0
while len(ts_rows) < NUM_TS and ts_attempts < 10000:
    ts_attempts += 1
    eid = rc(field_ids) if field_ids else rc(emp_ids)
    pid = rc(active_proj_ids) if active_proj_ids else rc(proj_ids)
    work_date = rd('2023-01-01','2024-11-30')
    key = (eid, pid, str(work_date))
    if key in ts_seen: continue
    ts_seen.add(key)
    # realistic hours
    reg = rg(8, 0.5, 2, lo=4, hi=10)
    ot = rg(0, 1.5, 2, lo=0, hi=4) if random.random() > 0.6 else 0.0
    dt_hrs = 0.0
    cc = rc(labor_cc_ids)
    per_diem = 75.0 if random.random() > 0.7 else 0.0
    cid_ts = None
    for c in crew_data:
        if c['pid'] == pid: cid_ts = c['id']; break
    approver = rc(foreman_ids) if foreman_ids else None
    approved = work_date + timedelta(days=ri(1,7)) if random.random() > 0.1 else None
    ts_rows.append((
        str(eid), str(pid),
        str(cid_ts) if cid_ts else 'NULL',
        dt(work_date), n(reg,2), n(ot,2), n(dt_hrs,2),
        str(cc), 'NULL',
        n(per_diem,2), 'NULL',
        str(approver) if approver else 'NULL',
        dt(approved)
    ))
ins('timesheets', ['employee_id','project_id','crew_id','work_date','regular_hours',
                   'overtime_hours','doubletime_hours','cost_code_id','cost_code_desc',
                   'per_diem','notes','approved_by_id','approved_date'], ts_rows)

# ─── 14. INSTALL RATES ──────────────────────────────────────────────────────
e("-- ── 14. INSTALL RATES ─────────────────────────────────────────")
NUM_IR = 360
ir_rows = []
act_codes = [('Conduit-EMT','LF',rg(100,20,1,lo=20)), ('Conduit-RMC','LF',rg(60,10,1,lo=15)),
             ('Wire-Pull','LF',rg(400,80,1,lo=100)), ('Device','EA',rg(8,2,1,lo=2)),
             ('Fixture','EA',rg(6,1.5,1,lo=1)), ('Panel-Termination','EA',rg(4,1,1,lo=1)),
             ('Cable-Tray','LF',rg(50,10,1,lo=10)), ('Transformer','EA',rg(1.5,0.5,2,lo=0.5))]
for _ in range(NUM_IR):
    eid = rc(field_ids) if field_ids else rc(emp_ids)
    pid = rc(active_proj_ids) if active_proj_ids else rc(proj_ids)
    cid_ir = None
    for c in crew_data:
        if c['pid'] == pid: cid_ir = c['id']; break
    work_date = rd('2023-01-01','2024-11-30')
    act_code, uom, base_rate = rc(act_codes)
    hrs = rg(8, 1, 2, lo=4, hi=10)
    rate = round(base_rate * rg(1.0, 0.15, 3, lo=0.4, hi=2.0), 3)
    qty_plan = round(rate * hrs * rg(1.0, 0.1, 2, lo=0.7, hi=1.3), 1)
    qty_act = round(qty_plan * rg(1.0, 0.15, 2, lo=0.6, hi=1.5), 1)
    actual_rate = round(qty_act / hrs, 3) if hrs > 0 else 0
    variance = round((qty_act - qty_plan) / qty_plan * 100, 2) if qty_plan > 0 else 0
    ir_rows.append((
        str(eid), str(pid),
        str(cid_ir) if cid_ir else 'NULL',
        dt(work_date), q(act_code),
        n(qty_plan,1), n(qty_act,1), q(uom),
        n(actual_rate,3), n(hrs,2), n(variance,2), 'NULL'
    ))
ins('install_rates', ['employee_id','project_id','crew_id','work_date','activity_code',
                      'quantity_planned','quantity_installed','unit_of_measure',
                      'install_rate','hours_worked','variance_pct','notes'], ir_rows)

# ─── 15. PROJECT BUDGET ─────────────────────────────────────────────────────
e("-- ── 15. PROJECT BUDGET ────────────────────────────────────────")
budget_rows = []
budget_seen = set()
for pid in proj_ids:
    proj = proj_data[pid-1]
    val = proj['val']
    # Assign 4-8 cost codes per project
    n_cc_proj = ri(4, 8)
    proj_ccs = random.sample(cc_ids, n_cc_proj)
    splits = [random.random() for _ in proj_ccs]
    total_split = sum(splits)
    for j, cc_id in enumerate(proj_ccs):
        key = (pid, cc_id)
        if key in budget_seen: continue
        budget_seen.add(key)
        frac = splits[j] / total_split
        bud_cost = round(val * frac, 2)
        bud_hrs = round(bud_cost / rg(55,10,2,lo=25), 1) if cc_id in labor_cc_ids else 0
        pct = rg(50, 25, 1, lo=0, hi=100) if proj['status'] in ('Active','Closeout','Complete') else rg(10,10,1,lo=0,hi=35)
        act_hrs = round(bud_hrs * pct / 100, 1)
        act_cost = round(bud_cost * rg(pct/100, 0.05, 4, lo=0, hi=1.2), 2)
        committed = round(bud_cost * rg(pct/100+0.1, 0.05, 4, lo=0, hi=1.0), 2)
        fac = round(bud_cost * rg(1.02, 0.08, 2, lo=0.8), 2)
        budget_rows.append((
            str(pid), str(cc_id),
            q(f"Budget allocation — {COST_CODES[cc_id-1][1]}"),
            n(bud_hrs,1), n(bud_cost,2), n(act_hrs,1), n(act_cost,2),
            n(committed,2), n(pct,1), n(fac,2)
        ))
ins('project_budget', ['project_id','cost_code_id','description','budgeted_hours',
                       'budgeted_cost','actual_hours','actual_cost','committed_cost',
                       'percent_complete','forecast_at_completion'], budget_rows)

# ─── 16. PURCHASE ORDERS ────────────────────────────────────────────────────
e("-- ── 16. PURCHASE ORDERS ───────────────────────────────────────")
NUM_PO = 400
po_number_pool = [f"PO-{str(i).zfill(7)}" for i in range(3000001, 3001000)]
po_statuses = ['Complete','Complete','Issued','Partial','Draft','Cancelled']
po_data = []
for i in range(NUM_PO):
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    vid = rc(vendor_ids)
    cc = rc(material_cc_ids + equip_cc_ids)
    po_type_desc = rc(['Electrical Materials','Equipment Rental','Specialty Materials',
                       'Wire & Cable Order','Panel Equipment','Lighting Package',
                       'Fire Alarm Materials','Low Voltage Materials'])
    issue_date = rd(proj['pstart'] or date(2020,1,1), date(2024,11,30))
    req_date = issue_date + timedelta(days=ri(7,60))
    amount = round(random.triangular(1000, 2500000, 45000), 2)
    st = rc(po_statuses)
    recv = amount * rg(0.5, 0.2, 4, lo=0) if st=='Partial' else (amount if st=='Complete' else 0)
    creator = rc(emp_ids)
    region_info = REGIONS[proj['rid']-1]
    delivery = f"{ri(100,9999)} Site Rd, {region_info[2]}, {region_info[3]}"
    po_data.append({
        'id': i+1, 'num': po_number_pool[i], 'pid': pid, 'vid': vid, 'cc': cc,
        'desc': po_type_desc, 'issue': issue_date, 'req': req_date,
        'amount': amount, 'recv': round(recv,2), 'status': st,
        'delivery': delivery, 'creator': creator
    })
po_rows = [(q(p['num']), str(p['pid']), str(p['vid']), str(p['cc']),
            q(p['desc']), dt(p['issue']), dt(p['req']),
            n(p['amount'],2), n(p['recv'],2), q(p['status']),
            q(p['delivery']), str(p['creator'])) for p in po_data]
ins('purchase_orders', ['po_number','project_id','vendor_id','cost_code_id','description',
                        'issue_date','required_date','po_amount','received_amount','status',
                        'delivery_address','created_by_id'], po_rows)
po_ids = [p['id'] for p in po_data]

# ─── 17. INVOICES ───────────────────────────────────────────────────────────
e("-- ── 17. INVOICES ──────────────────────────────────────────────")
NUM_INV = 420
inv_statuses = ['Paid','Paid','Paid','Approved','Pending','Disputed']
inv_rows = []
pay_methods = ['ACH','Check','Wire Transfer','Credit Card']
for i in range(NUM_INV):
    pid = rc(proj_ids)
    vid = rc(vendor_ids)
    poid = rc(po_ids)
    itype = rc(['Vendor','Vendor','Client Billing','Subcontractor'])
    inv_date = rd('2021-01-01','2024-11-30')
    due_date = inv_date + timedelta(days=ri(15,60))
    amount = round(random.triangular(500, 1500000, 28000), 2)
    tax = round(amount * rg(0, 0.09, 4, lo=0, hi=0.1), 2) if random.random() > 0.5 else 0
    ret = round(amount * rc([0, 0.05, 0.10]), 2)
    net = round(amount + tax - ret, 2)
    st = rc(inv_statuses)
    paid_date = due_date + timedelta(days=ri(-5,30)) if st=='Paid' else None
    pm = rc(pay_methods) if st=='Paid' else None
    inv_rows.append((
        q(f"INV-{ri(100000,999999)}"), str(pid), str(vid), str(poid), q(itype),
        dt(inv_date), dt(due_date), n(amount,2), n(tax,2), n(ret,2), n(net,2),
        q(st), dt(paid_date), q(pm) if pm else 'NULL'
    ))
ins('invoices', ['invoice_number','project_id','vendor_id','po_id','invoice_type',
                 'invoice_date','due_date','amount','tax_amount','retainage_held',
                 'net_amount','status','paid_date','payment_method'], inv_rows)

# ─── 18. SUBCONTRACTS ───────────────────────────────────────────────────────
e("-- ── 18. SUBCONTRACTS ──────────────────────────────────────────")
NUM_SUB = 220
sub_rows = []
sub_num_pool = [f"SUB-{str(i).zfill(6)}" for i in range(500001, 500500)]
sub_trades = ['Fire Alarm','Low Voltage / Data','Instrumentation & Controls','Fire Protection',
              'Solar / PV','Security & Access Control','TAB','Demolition','Concrete Work',
              'Mechanical — HVAC']
sub_statuses = ['Active','Complete','Active','Draft','Terminated']
for i in range(NUM_SUB):
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    vid = rc(subcontractor_vendor_ids)
    trade = rc(sub_trades)
    cval = round(random.triangular(5000, 2000000, 75000), 2)
    exec_date = rd(proj['pstart'] or date(2020,1,1), date(2024,6,1))
    sdate = exec_date + timedelta(days=ri(7,30))
    edate = sdate + timedelta(days=ri(30,400))
    ret = rc([5.0, 10.0])
    billed = round(cval * rg(0.6,0.2,4,lo=0,hi=1.0), 2)
    paid = round(billed * rg(0.85,0.1,4,lo=0,hi=1.0), 2)
    st = rc(sub_statuses)
    rating = rg(3.5,0.7,1,lo=1.0,hi=5.0)
    sub_rows.append((
        q(sub_num_pool[i]), str(pid), str(vid),
        q(f"Install and commission {trade} systems per project spec"),
        q(trade), n(cval,2), dt(exec_date), dt(sdate), dt(edate),
        n(ret,2), n(billed,2), n(paid,2), q(st), n(rating,1)
    ))
ins('subcontracts', ['subcontract_number','project_id','vendor_id','scope_of_work','trade',
                     'contract_value','executed_date','start_date','end_date','retainage_pct',
                     'amount_billed','amount_paid','status','performance_rating'], sub_rows)

# ─── 19. MATERIALS ──────────────────────────────────────────────────────────
e("-- ── 19. MATERIALS ─────────────────────────────────────────────")
mat_rows = []
mat_data = []
for i, item in enumerate(MATERIAL_LIST):
    if len(item) == 7:
        part_no, desc, cat_id, mfr, uom, unit_cost, lead = item
    else:
        part_no, desc, cat_id, mfr, uom, unit_cost, lead = item
    # prefer vendor in material_vendor_ids
    pref_vid = rc(material_vendor_ids)
    mat_rows.append((
        q(part_no), q(desc), str(cat_id), q(mfr),
        q(uom), n(unit_cost,4), str(lead), str(pref_vid), 'TRUE'
    ))
    mat_data.append({'id': i+1, 'part': part_no, 'uom': uom, 'cost': unit_cost, 'cat': cat_id})
ins('materials', ['part_number','description','category_id','manufacturer','unit_of_measure',
                  'unit_cost','lead_time_days','preferred_vendor_id','is_active'], mat_rows)
mat_ids = [m['id'] for m in mat_data]
NUM_MATS = len(mat_ids)

# ─── 20. INVENTORY ──────────────────────────────────────────────────────────
e("-- ── 20. INVENTORY ─────────────────────────────────────────────")
inv2_rows = []
inv2_seen = set()
for rid in region_ids:
    sample_mats = random.sample(mat_ids, min(ri(30,55), NUM_MATS))
    for mid in sample_mats:
        key = (mid, rid)
        if key in inv2_seen: continue
        inv2_seen.add(key)
        mat = mat_data[mid-1]
        on_hand = round(random.triangular(0, 2000, 150), 1)
        reserved = round(on_hand * rg(0.2,0.15,2,lo=0), 1)
        on_order = round(random.triangular(0, 500, 80), 1) if random.random()>0.5 else 0.0
        reorder_pt = round(random.triangular(5, 200, 40), 1)
        reorder_qty = round(reorder_pt * rg(3, 0.5, 1, lo=1), 1)
        last_counted = rd('2024-01-01','2024-11-30')
        wh = f"WH-{rid:02d}-{rc(['A','B','C'])}{ri(1,5):02d}"
        inv2_rows.append((
            str(mid), str(rid), q(wh), n(on_hand,1), n(reserved,1),
            n(on_order,1), n(reorder_pt,1), n(reorder_qty,1), dt(last_counted)
        ))
ins('inventory', ['material_id','region_id','warehouse_location','quantity_on_hand',
                  'quantity_reserved','quantity_on_order','reorder_point','reorder_quantity',
                  'last_counted_date'], inv2_rows)

# ─── 21. MATERIAL REQUISITIONS ──────────────────────────────────────────────
e("-- ── 21. MATERIAL REQUISITIONS ────────────────────────────────")
NUM_REQ = 380
req_pool = [f"REQ-{str(i).zfill(7)}" for i in range(7000001, 7001000)]
req_statuses = ['Issued','Issued','Approved','Pending','Partial','Cancelled']
req_rows = []
for i in range(NUM_REQ):
    pid = rc(proj_ids)
    mid = rc(mat_ids)
    mat = mat_data[mid-1]
    eid = rc(field_ids) if field_ids else rc(emp_ids)
    req_date = rd('2022-01-01','2024-11-30')
    req_by = req_date + timedelta(days=ri(3,21))
    qty_req = round(random.triangular(1, 500, 50), 1)
    unit_cost = mat['cost'] * rg(1.0,0.08,4,lo=0.01)
    total_cost = round(qty_req * unit_cost, 2)
    st = rc(req_statuses)
    qty_issued = round(qty_req * rg(1.0,0.1,2,lo=0,hi=1.0), 1) if st in ('Issued','Partial') else 0
    poid = rc(po_ids) if random.random()>0.4 else None
    req_rows.append((
        q(req_pool[i]), str(pid), str(mid), str(eid),
        dt(req_date), dt(req_by), n(qty_req,1), n(qty_issued,1),
        n(unit_cost,4), n(total_cost,2), q(st),
        str(poid) if poid else 'NULL', 'NULL'
    ))
ins('material_requisitions', ['req_number','project_id','material_id','requested_by_id',
                               'request_date','required_date','quantity_requested',
                               'quantity_issued','unit_cost','total_cost','status',
                               'po_id','notes'], req_rows)

# ─── 22. SAFETY INCIDENTS ───────────────────────────────────────────────────
e("-- ── 22. SAFETY INCIDENTS ──────────────────────────────────────")
NUM_INC = 310
inc_pool = [f"INC-{str(i).zfill(7)}" for i in range(9000001, 9001000)]
inc_rows = []
for i in range(NUM_INC):
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    inc_date = rd('2019-01-01','2024-11-30')
    inc_time = f"{ri(6,18):02d}:{rc(['00','15','30','45'])}:00"
    itype_info = random.choices(INCIDENT_TYPES, weights=[x[1] for x in INCIDENT_TYPES])[0]
    itype, _, sev = itype_info
    involved = rc(field_ids) if field_ids else rc(emp_ids)
    reported = rc(safety_ids) if safety_ids else rc(emp_ids)
    body = rc(BODY_PARTS) if itype not in ('Property Damage','Near Miss') else 'NULL'
    root = rc(ROOT_CAUSES)
    correct = rc(CORRECTIVE)
    days_lost = ri(0,30) if itype=='LTA' else (ri(1,5) if itype=='Recordable' else 0)
    osha_rec = itype in ('Recordable','LTA')
    osha_case = f"OSHA-{ri(100000,999999)}" if osha_rec else None
    inc_rows.append((
        q(inc_pool[i]), str(pid), dt(inc_date), q(inc_time),
        q(itype), q(sev),
        q(f"{itype} — {rc(['electrical arc','trip and fall','pinch point','material handling','struck by object','overexertion','contact with equipment'])}"),
        q(f"Floor {ri(1,10)}, Area {rc(['A','B','C','D'])}-{ri(1,20)}"),
        str(involved), str(reported),
        q(body) if body != 'NULL' else 'NULL',
        q(root), q(correct), str(days_lost),
        b(osha_rec), q(osha_case) if osha_case else 'NULL', 'FALSE'
    ))
ins('safety_incidents', ['incident_number','project_id','incident_date','incident_time',
                         'incident_type','severity','description','location_on_site',
                         'involved_employee_id','reported_by_id','body_part_affected',
                         'root_cause','corrective_action','days_lost','osha_recordable',
                         'osha_case_number','investigation_complete'], inc_rows)

# ─── 23. SAFETY CERTIFICATIONS ──────────────────────────────────────────────
e("-- ── 23. SAFETY CERTIFICATIONS ────────────────────────────────")
NUM_SCERTS = 420
sc_rows = []
for _ in range(NUM_SCERTS):
    eid = rc(emp_ids)
    ct_info = rc(SAFETY_CERT_TYPES)
    cname, ctype, issuer, _, valid_days = ct_info
    issue = rd('2017-01-01','2024-01-01')
    expiry = issue + timedelta(days=valid_days)
    cert_num = f"SC-{ri(100000,999999)}"
    status = 'Active' if expiry >= date.today() else 'Expired'
    sc_rows.append((
        str(eid), q(cname), q(ctype), q(issuer),
        dt(issue), dt(expiry), q(cert_num), q(status)
    ))
ins('safety_certifications', ['employee_id','certification_name','cert_type','issuing_body',
                              'issue_date','expiry_date','cert_number','status'], sc_rows)

# ─── 24. TOOLBOX TALKS ──────────────────────────────────────────────────────
e("-- ── 24. TOOLBOX TALKS ─────────────────────────────────────────")
NUM_TBT = 330
tbt_rows = []
for _ in range(NUM_TBT):
    pid = rc(proj_ids)
    talk_date = rd('2020-01-01','2024-11-30')
    topic = rc(TALK_TOPICS)
    conductor = rc(foreman_ids + safety_ids) if foreman_ids else rc(emp_ids)
    attendees = ri(4,22)
    duration = rc([15,20,20,20,30,30,30,45])
    tbt_rows.append((
        str(pid), dt(talk_date), q(topic), str(conductor),
        str(attendees), str(duration), 'NULL'
    ))
ins('toolbox_talks', ['project_id','talk_date','topic','conducted_by_id',
                      'attendee_count','duration_minutes','notes'], tbt_rows)

# ─── 25. INSPECTION RECORDS ─────────────────────────────────────────────────
e("-- ── 25. INSPECTION RECORDS ────────────────────────────────────")
NUM_INSP = 310
insp_rows = []
insp_results = ['Pass','Pass','Pass','Fail','Conditional','Pending']
for _ in range(NUM_INSP):
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    idate = rd(proj['pstart'] or date(2020,1,1), date(2024,11,30))
    itype = rc(INSPECTION_TYPES)
    inspector = rc(safety_ids + engineer_ids) if safety_ids else rc(emp_ids)
    ext_insp = rc([None, None, None, 'AHJ Inspector', 'Owner Rep', 'Third Party QC'])
    area = rc([f"Level {ri(1,10)} — {rc(['East','West','North','South'])} Zone",
               f"Electrical Room {ri(1,5)}", f"Exterior {rc(['North','South','East','West'])}",
               "Main Distribution Board", "Generator/UPS Room"])
    result = rc(insp_results)
    defects = ri(0,8) if result in ('Fail','Conditional') else ri(0,2)
    reinsp = idate + timedelta(days=ri(7,21)) if result=='Fail' else None
    notes = f"Deficiency found in {rc(['termination','conduit routing','grounding','labeling','clearances'])}" if defects > 0 else None
    insp_rows.append((
        str(pid), dt(idate), q(itype), str(inspector),
        q(ext_insp) if ext_insp else 'NULL',
        q(area), q(result), str(defects),
        q(notes) if notes else 'NULL', dt(reinsp)
    ))
ins('inspection_records', ['project_id','inspection_date','inspection_type','inspector_id',
                           'external_inspector','area_inspected','result','deficiencies_found',
                           'deficiency_notes','reinspection_date'], insp_rows)

# ─── 26. EQUIPMENT ──────────────────────────────────────────────────────────
e("-- ── 26. EQUIPMENT ─────────────────────────────────────────────")
NUM_EQ = 300
eq_data = []
eq_statuses = ['Available','In Use','In Use','Available','In Repair','Retired']
asset_counter = 1000
for i in range(NUM_EQ):
    eq_type_info = rc(EQ_TYPES)
    eq_type, makes, models = eq_type_info
    make = rc(makes); model = rc(models)
    year = ri(2010, 2024)
    asset_tag = f"RSNDN-{asset_counter:05d}"
    asset_counter += 1
    rid = rc(region_ids)
    p_date = date(year, ri(1,12), ri(1,28))
    cost = rf(500, 180000, 2)
    curr_val = round(cost * rg(0.6, 0.2, 4, lo=0.05, hi=1.0), 2)
    status = rc(eq_statuses)
    last_maint = rd('2023-01-01','2024-09-01')
    next_maint = last_maint + timedelta(days=ri(90,365))
    cal_expiry = rd('2024-01-01','2025-12-31') if 'Meter' in eq_type or 'Analyzer' in eq_type else None
    serial = f"SN{ri(10000000,99999999)}"
    eq_data.append({
        'id': i+1, 'tag': asset_tag, 'name': f"{make} {model}",
        'type': eq_type, 'make': make, 'model': model, 'year': year,
        'serial': serial, 'p_date': p_date, 'cost': cost, 'curr_val': curr_val,
        'status': status, 'rid': rid, 'last_maint': last_maint,
        'next_maint': next_maint, 'cal_exp': cal_expiry
    })

eq_rows = [(
    q(e_['tag']), q(e_['name']), q(e_['type']),
    q(e_['make']), q(e_['model']), q(e_['serial']),
    str(e_['year']), dt(e_['p_date']),
    n(e_['cost'],2), n(e_['curr_val'],2), q(e_['status']),
    str(e_['rid']), dt(e_['last_maint']), dt(e_['next_maint']),
    dt(e_['cal_exp']) if e_['cal_exp'] else 'NULL', 'NULL'
) for e_ in eq_data]
ins('equipment', ['asset_tag','equipment_name','equipment_type','make','model','serial_number',
                  'year','purchase_date','purchase_cost','current_value','status',
                  'region_id','last_maintenance_date','next_maintenance_date',
                  'calibration_expiry','notes'], eq_rows)
eq_ids = [e_['id'] for e_ in eq_data]

# ─── 27. EQUIPMENT ASSIGNMENTS ──────────────────────────────────────────────
e("-- ── 27. EQUIPMENT ASSIGNMENTS ────────────────────────────────")
NUM_EA = 350
ea_rows = []
conditions = ['Good','Good','Good','Fair','Poor']
for _ in range(NUM_EA):
    eid = rc(eq_ids)
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    emp = rc(emp_ids)
    pstart = proj['pstart'] or date(2020,1,1)
    a_date = rd(pstart, date(2024,11,30))
    duration = ri(1,90)
    r_date = a_date + timedelta(days=duration)
    daily_rate = rg(150, 80, 2, lo=25, hi=1200)
    total_cost = round(daily_rate * duration, 2)
    cond_out = rc(conditions)
    cond_in = rc(conditions) if r_date <= date.today() else None
    ea_rows.append((
        str(eid), str(pid), str(emp), dt(a_date), dt(r_date),
        q(cond_out), q(cond_in) if cond_in else 'NULL',
        n(daily_rate,2), n(total_cost,2), 'NULL'
    ))
ins('equipment_assignments', ['equipment_id','project_id','assigned_to_id','assigned_date',
                              'return_date','condition_out','condition_in','daily_rate',
                              'total_cost','notes'], ea_rows)

# ─── 28. MAINTENANCE RECORDS ────────────────────────────────────────────────
e("-- ── 28. MAINTENANCE RECORDS ───────────────────────────────────")
NUM_MR = 300
mr_types = ['Preventive','Preventive','Corrective','Calibration','Inspection']
mr_rows = []
maint_vendors = list(range(46, 51))  # maintenance vendors
for _ in range(NUM_MR):
    eid = rc(eq_ids)
    eq = eq_data[eid-1]
    m_date = rd('2020-01-01','2024-10-01')
    mtype = rc(mr_types)
    vid = rc(maint_vendors) if random.random()>0.4 else None
    desc = rc([
        'Scheduled oil change and filter replacement',
        'Hydraulic fluid check and top-off',
        'Battery load test and replacement',
        'Annual calibration — per NIST traceable standards',
        'Tire inspection and rotation',
        'Electrical system diagnostic',
        'Boom function test and lubrication',
        'Brake inspection and adjustment',
        'Safety interlock functional test',
        'Greased all fittings and moving parts',
    ])
    parts = rc([None,'Hydraulic filter','Oil filter','Battery','Tires','Hydraulic hose','Fuse block']) 
    cost = round(random.triangular(50, 8000, 400), 2)
    hrs_out = round(random.triangular(0, 48, 4), 1)
    next_m = m_date + timedelta(days=ri(90,365))
    mr_rows.append((
        str(eid), dt(m_date), q(mtype),
        q(rc(['In-House','Field Service','Service Center'])),
        str(vid) if vid else 'NULL', q(desc),
        q(parts) if parts else 'NULL',
        n(cost,2), n(hrs_out,1), dt(next_m)
    ))
ins('maintenance_records', ['equipment_id','maintenance_date','maintenance_type',
                            'performed_by','vendor_id','description','parts_replaced',
                            'cost','hours_out_of_service','next_maintenance_date'], mr_rows)

# ─── 29. BIM MODELS ─────────────────────────────────────────────────────────
e("-- ── 29. BIM MODELS ────────────────────────────────────────────")
NUM_BIM = 120
bim_data = []
bim_statuses = ['Approved','In Review','Approved','Draft','Superseded']
disciplines = ['Electrical','Electrical','Electrical','Low Voltage','Fire Alarm']
softwares = ['Autodesk Revit','AutoCAD MEP','Navisworks Manage','Revit MEP','Procore BIM']
for i in range(NUM_BIM):
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    disc = rc(disciplines)
    ver = f"R{ri(1,8):02d}"
    sw = rc(softwares)
    fname = f"{proj['num']}_{disc.replace(' ','_')}_{ver}.rvt"
    fsize = rg(85, 40, 1, lo=5, hi=450)
    clashes = ri(0, 85)
    resolved = ri(0, clashes)
    creator = rc(engineer_ids) if engineer_ids else rc(emp_ids)
    last_up = rd(proj['pstart'] or date(2020,1,1), date(2024,11,30))
    st = rc(bim_statuses)
    bim_data.append({'id': i+1, 'pid': pid, 'name': f"{disc} Model {ver}", 'disc': disc,
                     'ver': ver, 'sw': sw, 'fname': fname, 'fsize': fsize,
                     'clashes': clashes, 'resolved': resolved, 'creator': creator,
                     'last_up': last_up, 'status': st})
bim_rows = [(str(b['pid']), q(b['name']), q(b['disc']), q(b['ver']), q(b['sw']),
             q(b['fname']), n(b['fsize'],1), str(b['clashes']), str(b['resolved']),
             str(b['creator']), dt(b['last_up']), q(b['status']))
            for b in bim_data]
ins('bim_models', ['project_id','model_name','discipline','model_version','software',
                   'file_name','file_size_mb','clash_count','resolved_clashes',
                   'created_by_id','last_updated','status'], bim_rows)
bim_ids = [b['id'] for b in bim_data]

# ─── 30. PREFAB ASSEMBLIES ──────────────────────────────────────────────────
e("-- ── 30. PREFAB ASSEMBLIES ────────────────────────────────────")
NUM_PA = 320
pa_statuses = ['Complete','Installed','In Fabrication','Designed','Shipped','Complete']
pa_rows = []
for i in range(NUM_PA):
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    bim_pid = [b['id'] for b in bim_data if b['pid']==pid]
    bid = rc(bim_pid) if bim_pid else None
    asm_num = f"PA-{pid:03d}-{i+1:04d}"
    atype = rc(ASSEMBLY_TYPES)
    qty = ri(1, 40)
    est_hrs = round(random.triangular(0.5, 80, 8), 1)
    act_hrs = round(est_hrs * rg(1.0,0.12,2,lo=0.5)) if random.random()>0.3 else None
    mat_cost = round(random.triangular(100, 15000, 1200), 2)
    lab_cost = round((act_hrs or est_hrs) * rg(55,8,2,lo=25), 2)
    st = rc(pa_statuses)
    pstart = proj['pstart'] or date(2021,1,1)
    fab_start = rd(pstart, date(2024,6,1))
    fab_end = fab_start + timedelta(days=ri(1,30))
    ship_date = fab_end + timedelta(days=ri(1,14)) if st in ('Shipped','Installed') else None
    install_date = ship_date + timedelta(days=ri(1,14)) if (ship_date and st=='Installed') else None
    loc = rc(['Level 1','Level 2','Level 3','Basement','Roof','Penthouse']) + f" — Zone {rc(['A','B','C','D'])}"
    pa_rows.append((
        str(pid), str(bid) if bid else 'NULL',
        q(asm_num), q(f"{atype} — {rc(['Type A','Type B','Standard','Custom'])}" ),
        q(atype), str(qty), n(est_hrs,1),
        n(act_hrs,1) if act_hrs else 'NULL',
        n(mat_cost,2), n(lab_cost,2), q(st),
        dt(fab_start), dt(fab_end), dt(ship_date), dt(install_date), q(loc)
    ))
ins('prefab_assemblies', ['project_id','bim_id','assembly_number','assembly_name',
                          'assembly_type','quantity','estimated_hours','actual_hours',
                          'material_cost','labor_cost','status','fabrication_start',
                          'fabrication_end','ship_date','install_date',
                          'location_in_building'], pa_rows)

# ─── 31. WORK ACTIVITIES ────────────────────────────────────────────────────
e("-- ── 31. WORK ACTIVITIES ───────────────────────────────────────")
NUM_WA = 420
wa_data = []
wa_statuses = ['In Progress','Complete','Not Started','On Hold','In Progress','Complete']
act_counter = {}
for i in range(NUM_WA):
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    act_counter[pid] = act_counter.get(pid, 0) + 1
    phase = rc(PHASES)
    acts_for_phase = ACTIVITY_NAMES[phase]
    aname = rc(acts_for_phase)
    acode = f"E-{phase[:3].upper()}-{act_counter[pid]:03d}"
    pstart = proj['pstart'] or date(2020,1,1)
    pend = proj['pend']
    a_start = rd(pstart, pend - timedelta(days=30))
    a_finish = a_start + timedelta(days=ri(5,90))
    act_start = a_start + timedelta(days=ri(-5,15)) if proj['status'] != 'Preconstruction' else None
    act_finish = act_start + timedelta(days=ri(5,90)) if (act_start and random.random()>0.4) else None
    bud_hrs = round(random.triangular(8, 800, 80), 1)
    pct = rg(60,25,1,lo=0,hi=100) if proj['status'] in ('Active','Closeout','Complete') else 0
    act_hrs = round(bud_hrs * pct / 100, 1)
    st = rc(wa_statuses)
    cc = rc(labor_cc_ids + material_cc_ids)
    pred_id = wa_data[i-1]['id'] if i>0 and random.random()>0.5 else None
    wa_data.append({'id': i+1, 'pid': pid, 'code': acode, 'name': aname,
                    'phase': phase, 'pstart': a_start, 'pfinish': a_finish,
                    'astart': act_start, 'afinish': act_finish,
                    'bud_hrs': bud_hrs, 'act_hrs': act_hrs, 'pct': pct,
                    'pred': pred_id, 'cc': cc, 'status': st})
wa_rows = [(
    str(w['pid']), q(w['code']), q(w['name']), q(w['phase']),
    dt(w['pstart']), dt(w['pfinish']),
    dt(w['astart']), dt(w['afinish']),
    n(w['bud_hrs'],1), n(w['act_hrs'],1), n(w['pct'],1),
    str(w['pred']) if w['pred'] else 'NULL',
    str(w['cc']), q(w['status'])
) for w in wa_data]
ins('work_activities', ['project_id','activity_code','activity_name','phase',
                        'planned_start','planned_finish','actual_start','actual_finish',
                        'budgeted_hours','actual_hours','percent_complete',
                        'predecessor_id','cost_code_id','status'], wa_rows)
wa_ids = [w['id'] for w in wa_data]

# ─── 32. PRODUCTIVITY LOGS ──────────────────────────────────────────────────
e("-- ── 32. PRODUCTIVITY LOGS ────────────────────────────────────")
NUM_PL = 400
pl_rows = []
uom_by_act = {'Conduit':'LF','Wire Pull':'LF','Device':'EA','Fixture':'EA',
              'Panel':'EA','Tray':'LF','Transformer':'EA','Cable':'LF'}
for _ in range(NUM_PL):
    pid = rc(proj_ids)
    wa_pid = [w['id'] for w in wa_data if w['pid']==pid]
    aid = rc(wa_pid) if wa_pid else rc(wa_ids)
    wa = wa_data[aid-1]
    cr_pid = [c['id'] for c in crew_data if c['pid']==pid]
    cid_pl = rc(cr_pid) if cr_pid else rc(crew_ids)
    log_date = rd('2022-01-01','2024-11-30')
    crew_size = ri(2,10)
    hrs = round(crew_size * rg(8,0.5,2,lo=4,hi=10), 2)
    uom = rc(list(uom_by_act.values()))
    base_rate = rg(50, 20, 2, lo=5, hi=300)
    qty_plan = round(base_rate * hrs * 0.1 * rg(1.0,0.1,2,lo=0.7), 1)
    qty_act = round(qty_plan * rg(1.0,0.15,2,lo=0.5,hi=1.4), 1)
    rate = round(qty_act / hrs, 3) if hrs > 0 else 0
    weather = rc(WEATHER)
    delay_hrs = round(rg(0,0.5,2,lo=0,hi=3), 2) if random.random()>0.7 else 0.0
    delay_reason = rc(DELAY_REASONS) if delay_hrs > 0 else None
    pl_rows.append((
        str(pid), str(cid_pl), str(aid), dt(log_date),
        str(crew_size), n(hrs,2), n(qty_plan,1), n(qty_act,1),
        q(uom), n(rate,3), q(weather), n(delay_hrs,2),
        q(delay_reason) if delay_reason else 'NULL', 'NULL'
    ))
ins('productivity_logs', ['project_id','crew_id','activity_id','log_date','crew_size',
                          'hours_worked','quantity_planned','quantity_installed',
                          'unit_of_measure','install_rate','weather_condition',
                          'delay_hours','delay_reason','notes'], pl_rows)

# ─── 33. RFIs ───────────────────────────────────────────────────────────────
e("-- ── 33. RFIs ──────────────────────────────────────────────────")
NUM_RFI = 350
rfi_seen = {}
rfi_rows = []
rfi_statuses = ['Closed','Answered','Open','Open','Void']
for _ in range(NUM_RFI):
    pid = rc(proj_ids)
    rfi_seen[pid] = rfi_seen.get(pid, 0) + 1
    rfi_num = f"RFI-{rfi_seen[pid]:04d}"
    subj = rc(RFI_SUBJECTS)
    submitter = rc(engineer_ids + field_ids) if engineer_ids else rc(emp_ids)
    proj = proj_data[pid-1]
    sub_date = rd(proj['pstart'] or date(2020,1,1), date(2024,11,30))
    req_by = sub_date + timedelta(days=ri(5,14))
    st = rc(rfi_statuses)
    answered = sub_date + timedelta(days=ri(7,30)) if st in ('Answered','Closed') else None
    cost_impact = round(random.triangular(0, 50000, 0), 2)
    sched_impact = ri(0, 14) if cost_impact > 0 else 0
    answer = f"Refer to revised drawing {rc(['E-001','E-002','E-003','E-004','E-100','E-200'])} rev {ri(1,5)}. {rc(['Coordinate with GC.','Proceed as shown.','Submit RFI response for record.','No cost impact anticipated.'])}" if st in ('Answered','Closed') else None
    rfi_rows.append((
        str(pid), q(rfi_num), q(subj[:200]),
        q(f"Please clarify {subj[:100]}. Provide direction for field installation."),
        str(submitter), dt(sub_date), dt(req_by), dt(answered),
        q(st), n(cost_impact,2), str(sched_impact),
        q(answer) if answer else 'NULL'
    ))
ins('rfis', ['project_id','rfi_number','subject','description','submitted_by_id',
             'submitted_date','required_by_date','answered_date','status',
             'cost_impact','schedule_impact_days','answer'], rfi_rows)

# ─── 34. SUBMITTALS ─────────────────────────────────────────────────────────
e("-- ── 34. SUBMITTALS ────────────────────────────────────────────")
NUM_SUB2 = 320
sub2_seen = {}
sub2_rows = []
sub2_statuses = ['Approved','Approved','Approved As Noted','Under Review','Rejected','Resubmit','Pending']
for _ in range(NUM_SUB2):
    pid = rc(proj_ids)
    sub2_seen[pid] = sub2_seen.get(pid, 0) + 1
    sub_num = f"SUB-{sub2_seen[pid]:04d}"
    spec = rc(SUBMITTAL_SPECS)
    vid = rc(vendor_ids)
    proj = proj_data[pid-1]
    sub_date = rd(proj['pstart'] or date(2020,1,1), date(2024,10,30))
    req_by = sub_date + timedelta(days=ri(7,21))
    st = rc(sub2_statuses)
    rev_date = sub_date + timedelta(days=ri(5,21)) if st not in ('Pending',) else None
    reviewer = rc(engineer_ids + pm_ids) if engineer_ids else rc(emp_ids)
    desc = spec.split('—')[1].strip() if '—' in spec else spec
    sub2_rows.append((
        str(pid), q(sub_num), q(spec[:50]),
        q(f"{desc} submittal package"),
        str(vid), dt(sub_date), dt(req_by), dt(rev_date),
        q(st), str(reviewer), 'NULL'
    ))
ins('submittals', ['project_id','submittal_number','spec_section','description','vendor_id',
                   'submitted_date','required_by_date','reviewed_date','status',
                   'reviewer_id','notes'], sub2_rows)

# ─── 35. PUNCHLIST ITEMS ────────────────────────────────────────────────────
e("-- ── 35. PUNCHLIST ITEMS ───────────────────────────────────────")
NUM_PL2 = 430
pl2_rows = []
priorities = ['Critical','High','Medium','Medium','Low','Low']
pl2_statuses = ['Complete','Complete','In Progress','Open','Verified','Open']
pl_counter = {}
for _ in range(NUM_PL2):
    pid = rc(proj_ids)
    pl_counter[pid] = pl_counter.get(pid, 0) + 1
    item_num = f"PL-{pl_counter[pid]:04d}"
    area = rc(PUNCHLIST_AREAS)
    desc = rc(PUNCHLIST_DESCS)
    priority = rc(priorities)
    assigned = rc(field_ids + foreman_ids) if field_ids else rc(emp_ids)
    proj = proj_data[pid-1]
    id_date = rd(proj['pstart'] or date(2022,1,1), date(2024,11,30))
    due = id_date + timedelta(days=ri(3,30))
    st = rc(pl2_statuses)
    completed = due + timedelta(days=ri(-5,10)) if st in ('Complete','Verified') else None
    verifier = rc(pm_ids + engineer_ids) if pm_ids else None
    cost_tc = round(random.triangular(0, 2500, 200), 2)
    pl2_rows.append((
        str(pid), q(item_num), q(area), q(desc),
        q(priority), str(assigned), dt(id_date), dt(due), dt(completed),
        q(st), str(verifier) if verifier else 'NULL', n(cost_tc,2)
    ))
ins('punchlist_items', ['project_id','item_number','area','description','priority',
                        'assigned_to_id','identified_date','due_date','completed_date',
                        'status','verified_by_id','cost_to_complete'], pl2_rows)

# ─── 36. PROJECT DOCUMENTS ──────────────────────────────────────────────────
e("-- ── 36. PROJECT DOCUMENTS ────────────────────────────────────")
NUM_DOCS = 320
doc_rows = []
doc_statuses = ['Final','Final','Draft','Final','Superseded']
for i in range(NUM_DOCS):
    pid = rc(proj_ids)
    proj = proj_data[pid-1]
    dtype = rc(DOC_TYPES)
    preparer = rc(engineer_ids + pm_ids) if engineer_ids else rc(emp_ids)
    approver = rc(pm_ids) if pm_ids else rc(emp_ids)
    prep_date = rd(proj['pstart'] or date(2021,1,1), date(2024,11,30))
    appr_date = prep_date + timedelta(days=ri(3,21))
    doc_num = f"DOC-{proj['num'][-5:]}-{i+1:04d}"
    rev = f"Rev{ri(0,5)}"
    fname = f"{dtype.replace(' ','_').replace('&','and').replace('/','_')}_{doc_num}_{rev}.pdf"
    st = rc(doc_statuses)
    doc_rows.append((
        str(pid), q(dtype), q(f"{proj_data[pid-1]['num']} — {dtype}"),
        q(doc_num), q(rev), str(preparer), dt(prep_date),
        str(approver), dt(appr_date), q(st),
        q(f"/projects/{proj_data[pid-1]['num']}/docs/{fname}"), 'NULL'
    ))
ins('project_documents', ['project_id','document_type','document_name','document_number',
                          'revision','prepared_by_id','prepared_date','approved_by_id',
                          'approved_date','status','file_path','notes'], doc_rows)

# ─── 37. WARRANTIES ─────────────────────────────────────────────────────────
e("-- ── 37. WARRANTIES ────────────────────────────────────────────")
NUM_WAR = 220
war_rows = []
war_statuses = ['Active','Active','Expired','Claimed','Active']
for _ in range(NUM_WAR):
    pid = rc(proj_ids)
    vid = rc(vendor_ids)
    proj = proj_data[pid-1]
    wtype = rc(WARRANTY_TYPES)
    desc = rc(['Electrical systems','Distribution equipment','Lighting system',
               'Fire alarm system','Generator & ATS','Motor control centers',
               'UPS system','Solar PV system','Low voltage / data'])
    equip = rc(['All electrical systems','Switchgear and panelboards','Emergency power system',
                'Installed fixtures','Fire alarm panel and devices',
                'Motors and starters','Transformers'])
    proj_end = proj['aend'] or proj['pend']
    sdate = proj_end - timedelta(days=ri(-30,30))
    years = rc([1,1,1,2,2,5,10])
    edate = sdate + timedelta(days=365*years)
    wval = round(random.triangular(500, 250000, 12000), 2)
    fn2 = rc(FIRST_NAMES_M + FIRST_NAMES_F)
    ln2 = rc(LAST_NAMES)
    st = 'Expired' if edate < date.today() else rc(war_statuses[:2] + war_statuses[3:])
    war_rows.append((
        str(pid), str(vid), q(wtype), q(f"{wtype} — {desc}"),
        q(equip), dt(sdate), dt(edate), n(wval,2),
        q(f"{fn2} {ln2}"), q(f"({ri(201,999)}) {ri(200,999)}-{ri(1000,9999)}"),
        q(f"{fn2.lower()}.{ln2.lower()}@warranty.com"), q(st)
    ))
ins('warranties', ['project_id','vendor_id','warranty_type','description','equipment_covered',
                   'start_date','end_date','warranty_value','contact_name','contact_phone',
                   'contact_email','status'], war_rows)

e("COMMIT;")
e("")
e("-- ============================================================")
e("-- Seed complete. Run ANALYZE after loading to update statistics.")
e("-- ============================================================")
e("ANALYZE;")

# Write output
with open(Path(__file__).resolve().parent / 'rosendin_seed.sql', 'w', encoding='utf-8') as f:
    f.write('\n'.join(sql_parts))

print(f"Generated {len(sql_parts)} SQL lines")
print(f"Output written to {Path(__file__).resolve().parent / 'rosendin_seed.sql'}")