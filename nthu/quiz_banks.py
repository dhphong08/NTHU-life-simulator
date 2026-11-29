"""
NTHU SURVIVAL - QUIZ BANKS, SHORT EDITION (data only)
9 subjects x 14 questions = 126 questions.

Tuple format:  (question, correct_answer, [3 wrong answers], short_hint)
Mix per subject: definitions + quick one-step problems (medium difficulty).
Subjects follow the NTHU IBP Group B (EECS) first year, plus the extra
subjects you asked for (Chem, Econ, Accounting).
"""

CALC_B1 = [
    ("lim (x^2 - 9)/(x - 3) as x -> 3?", "6", ["0", "3", "No limit"], "Factor: x + 3."),
    ("d/dx of x^5?", "5x^4", ["x^4", "5x^5", "4x^5"], "Power rule."),
    ("d/dx of sin(x)?", "cos(x)", ["-cos(x)", "sin(x)", "-sin(x)"], ""),
    ("d/dx of e^x?", "e^x", ["x e^(x-1)", "e", "1/x"], "e^x is its own derivative."),
    ("The derivative gives the ___ of a curve.", "Slope of the tangent", ["Area under it", "Total length", "Average value"], ""),
    ("d/dx of 3x^2 + 2x?", "6x + 2", ["3x + 2", "6x^2 + 2", "6x"], ""),
    ("lim sin(x)/x as x -> 0?", "1", ["0", "Infinity", "Undefined"], "A classic limit."),
    ("Integral of 2x dx?", "x^2 + C", ["2x^2 + C", "2 + C", "x + C"], ""),
    ("Integral of x^2 from 0 to 3?", "9", ["3", "27", "6"], "x^3/3 at 3 = 9."),
    ("f is continuous at a when...", "lim f(x) = f(a)", ["f'(a) = 0", "f(a) = 0", "f is increasing"], ""),
    ("If f'(x) > 0 on an interval, f is...", "Increasing", ["Decreasing", "Constant", "Concave"], ""),
    ("d/dx of (2x + 1)^3?", "6(2x + 1)^2", ["3(2x + 1)^2", "2(2x + 1)^3", "6(2x + 1)"], "Chain rule."),
    ("Critical points occur where f'(x) is...", "0 or undefined", ["Positive", "Equal to f(x)", "Always 1"], ""),
    ("d/dx of x e^x?", "e^x + x e^x", ["x e^x", "e^x", "x e^(x-1)"], "Product rule."),
]

PHYS_B1 = [
    ("SI unit of force?", "Newton", ["Joule", "Watt", "Pascal"], ""),
    ("A car goes 0 to 20 m/s in 5 s. Acceleration?", "4 m/s^2", ["100 m/s^2", "25 m/s^2", "0.25 m/s^2"], "a = change in v / t."),
    ("F = 12 N, m = 3 kg. Acceleration?", "4 m/s^2", ["36 m/s^2", "9 m/s^2", "0.25 m/s^2"], "a = F/m."),
    ("Kinetic energy of 2 kg at 3 m/s?", "9 J", ["6 J", "18 J", "12 J"], "KE = (1/2) m v^2."),
    ("Work by 10 N over 5 m (same direction)?", "50 J", ["2 J", "15 J", "5 J"], "W = F d."),
    ("Newton's first law is the law of...", "Inertia", ["Gravity", "Action-reaction", "Energy"], ""),
    ("Max projectile range (no drag) is at...", "45 degrees", ["30 degrees", "60 degrees", "90 degrees"], ""),
    ("Dropped for 2 s (g = 10). Speed?", "20 m/s", ["10 m/s", "40 m/s", "5 m/s"], "v = g t."),
    ("Momentum of 4 kg at 5 m/s?", "20 kg m/s", ["9 kg m/s", "1.25 kg m/s", "80 kg m/s"], "p = m v."),
    ("10 kg box, friction coefficient 0.3, g = 10. Friction force?", "30 N", ["3 N", "100 N", "300 N"], "f = mu m g."),
    ("Spring k = 200 N/m, stretched 0.1 m. Energy?", "1 J", ["2 J", "20 J", "0.1 J"], "(1/2) k x^2."),
    ("Distance doubles. Gravity becomes...", "1/4", ["1/2", "2x", "Same"], "Inverse-square law."),
    ("Centripetal force points...", "Toward the center", ["Along the motion", "Away from center", "Upward"], ""),
    ("2 kg at 6 m/s sticks to 4 kg at rest. Final speed?", "2 m/s", ["3 m/s", "4 m/s", "1.5 m/s"], "12 = 6 v."),
]

I2P_1 = [
    ("print(7 // 2)", "3", ["3.5", "4", "1"], "Floor division."),
    ("print(7 % 3)", "1", ["2", "0", "2.33"], "Remainder."),
    ("type(3 / 2) is...", "float", ["int", "str", "double"], "/ gives a float."),
    ("print('abc'.upper())", "ABC", ["abc", "Abc", "Error"], ""),
    ("print([1, 2, 3][-1])", "3", ["1", "2", "Error"], "-1 is the last item."),
    ("for i in range(3): print(i) prints...", "0 1 2", ["1 2 3", "0 1 2 3", "3 3 3"], ""),
    ("Which type is mutable?", "list", ["tuple", "str", "int"], ""),
    ("print('NTHU'[::-1])", "UHTN", ["NTHU", "NTH", "UNTH"], "Step -1 reverses."),
    ("def f(x, y=2): return x * y\nprint(f(3))", "6", ["5", "3", "Error"], "y defaults to 2."),
    ("print([x * x for x in range(4)])", "[0, 1, 4, 9]", ["[1, 4, 9, 16]", "[0, 1, 2, 3]", "[0, 2, 4, 6]"], ""),
    ("d = {'a': 1}\nprint(d.get('b', 0))", "0", ["None", "Error", "1"], "Default value."),
    ("a = [1, 2]; b = a; b.append(3)\nprint(a)", "[1, 2, 3]", ["[1, 2]", "[3]", "Error"], "Same list object."),
    ("int('abc') raises...", "ValueError", ["TypeError", "NameError", "Nothing"], ""),
    ("print('5' + '3')", "53", ["8", "5 3", "Error"], "Strings concatenate."),
]

LOGIC = [
    ("Binary 1101 in decimal?", "13", ["11", "14", "15"], "8 + 4 + 1."),
    ("0x2F in decimal?", "47", ["37", "32", "63"], "2 x 16 + 15."),
    ("Which gate is universal?", "NAND", ["AND", "OR", "XOR"], ""),
    ("A + AB simplifies to...", "A", ["B", "A + B", "AB"], "Absorption law."),
    ("NOT(A AND B) equals...", "(NOT A) OR (NOT B)", ["(NOT A) AND (NOT B)", "A OR B", "A AND B"], "De Morgan."),
    ("XOR outputs 1 when inputs...", "Differ", ["Are equal", "Are both 1", "Are both 0"], ""),
    ("Half adder: carry = ?", "A AND B", ["A XOR B", "A OR B", "NOT A"], "Sum is A XOR B."),
    ("Select lines for a 4:1 mux?", "2", ["1", "3", "4"], "log2(4)."),
    ("A D flip-flop updates...", "On the clock edge", ["Whenever D changes", "Never", "Only at reset"], ""),
    ("Which circuit has memory?", "Sequential", ["Combinational", "Both", "Neither"], ""),
    ("Moore FSM outputs depend on...", "Current state only", ["Inputs only", "Clock only", "Nothing"], ""),
    ("Fewest flip-flops for a mod-10 counter?", "4", ["3", "5", "10"], "2^4 = 16 >= 10."),
    ("-5 in 8-bit two's complement?", "11111011", ["10000101", "11111010", "00000101"], "Invert 5, add 1."),
    # ("‹" and not "<": Ursina reads <...> in a text as a colour tag and drops the "<")
    ("Which Verilog is a flip-flop?", "always @(posedge clk) q ‹= d;", ["assign q = d;", "always @(*) q = d;", "initial q = d;"], ""),
]

DISCRETE = [
    ("P -> Q is false only when...", "P true, Q false", ["P false, Q true", "Both false", "Both true"], ""),
    ("Contrapositive of P -> Q?", "NOT Q -> NOT P", ["Q -> P", "NOT P -> NOT Q", "P AND Q"], ""),
    ("Subsets of a 4-element set?", "16", ["8", "12", "4"], "2^4."),
    ("C(5, 2) = ?", "10", ["20", "25", "7"], "5!/(2! 3!)."),
    ("Ways to arrange 4 books?", "24", ["16", "12", "8"], "4!."),
    ("13 people, 12 months. Guaranteed...", "Two share a birth month", ["All differ", "Exactly one pair", "None share"], "Pigeonhole."),
    ("17 mod 5 = ?", "2", ["3", "1", "12"], "17 = 3x5 + 2."),
    ("gcd(12, 18) = ?", "6", ["3", "9", "36"], ""),
    ("A tree with 10 vertices has ___ edges.", "9", ["10", "11", "8"], "n - 1."),
    ("A graph has 7 edges. Sum of degrees?", "14", ["7", "21", "49"], "Handshake: 2 x edges."),
    ("An equivalence relation is...", "Reflexive, symmetric, transitive", ["Reflexive only", "Symmetric only", "A function"], ""),
    ("A bijection is...", "One-to-one and onto", ["One-to-one only", "Onto only", "A relation"], ""),
    ("|A| = 5, |B| = 4, |A and B| = 2. |A or B| = ?", "7", ["9", "11", "5"], "5 + 4 - 2."),
    ("Negation of 'for all x, P(x)'?", "Some x has NOT P(x)", ["For all x, NOT P(x)", "Some x has P(x)", "No x has P(x)"], ""),
]

ZH_BASIC1 = [
    ("你好 (nǐ hǎo) means?", "Hello", ["Goodbye", "Thank you", "Sorry"], ""),
    ("謝謝 (xièxie) means?", "Thank you", ["Sorry", "Please", "Hello"], ""),
    ("對不起 (duìbuqǐ) means?", "Sorry", ["Thank you", "Hello", "Goodbye"], ""),
    ("再見 (zàijiàn) means?", "Goodbye", ["Hello", "Thank you", "Sorry"], ""),
    ("學生 (xuéshēng) means?", "Student", ["Teacher", "Friend", "Doctor"], "老師 = teacher."),
    ("Reply to 謝謝: 不客氣 (bú kèqì) means?", "You're welcome", ["I'm sorry", "Goodbye", "How much?"], ""),
    ("我叫 (wǒ jiào) ... means?", "My name is...", ["I am hungry", "I want...", "I live in..."], ""),
    ("十二 (shí'èr) is?", "12", ["2", "20", "10"], "十 = 10, 二 = 2."),
    ("多少錢 (duōshǎo qián)?", "How much is it?", ["Where is it?", "What time?", "Who is it?"], "Night market phrase."),
    ("洗手間 (xǐshǒujiān) is the...", "Restroom", ["Library", "Kitchen", "Bus stop"], ""),
    ("悠遊卡 (yōuyóukǎ) is the...", "EasyCard (transit card)", ["Student ID", "ARC", "Library card"], ""),
    ("Which means 'horse'?", "馬 (mǎ)", ["媽 (mā)", "麻 (má)", "罵 (mà)"], "Tones change meaning."),
    ("Taiwan mainly writes with...", "Traditional characters", ["Simplified characters", "Pinyin only", "Katakana"], ""),
    ("ㄅㄆㄇㄈ (zhuyin) is a...", "Pronunciation system", ["Number system", "Currency", "Calendar"], "Also called Bopomofo."),
]

CHEM = [
    ("Atomic number = number of...", "Protons", ["Neutrons", "Electrons + neutrons", "Isotopes"], ""),
    ("Avogadro's number is about...", "6.02 x 10^23", ["3.0 x 10^8", "9.8", "1.6 x 10^-19"], "Particles per mole."),
    ("Molar mass of H2O?", "18 g/mol", ["17 g/mol", "10 g/mol", "34 g/mol"], "2(1) + 16."),
    ("An ionic bond forms by...", "Electron transfer", ["Electron sharing", "Proton sharing", "Nuclear fission"], ""),
    ("pH of a neutral solution?", "7", ["0", "1", "14"], ""),
    ("2H2 + O2 -> ?H2O. The coefficient is...", "2", ["1", "3", "4"], "Balance the oxygen."),
    ("Moles in 36 g of water?", "2 mol", ["1 mol", "18 mol", "0.5 mol"], "36 / 18."),
    ("Noble gases are stable because...", "Full valence shell", ["No electrons", "One valence electron", "They are heavy"], ""),
    ("An exothermic reaction...", "Releases heat", ["Absorbs heat", "Has no energy change", "Needs a catalyst"], ""),
    ("2 mol in 0.5 L. Molarity?", "4 M", ["1 M", "0.25 M", "2 M"], "M = mol / L."),
    ("Oxidation is...", "Loss of electrons", ["Gain of electrons", "Gain of protons", "Loss of neutrons"], "OIL RIG."),
    ("Shape of H2O?", "Bent", ["Linear", "Tetrahedral", "Planar triangle"], "Two lone pairs."),
    ("Halve the volume (constant T). Pressure...", "Doubles", ["Halves", "Stays the same", "Quadruples"], "Boyle's law."),
    ("Most electronegative element?", "Fluorine", ["Oxygen", "Cesium", "Helium"], ""),
]

ECON = [
    ("Opportunity cost is...", "Best alternative given up", ["Money price paid", "Total cost", "Interest paid"], ""),
    ("Law of demand: price up, quantity demanded...", "Down", ["Up", "Unchanged", "Doubles"], "Other things equal."),
    ("Coffee price rises. Demand for tea (substitute)...", "Rises", ["Falls", "Unchanged", "Vanishes"], ""),
    ("Market equilibrium is where...", "Qd = Qs", ["Price = 0", "Supply = 0", "Demand = 0"], ""),
    ("A price ceiling below equilibrium causes...", "A shortage", ["A surplus", "Nothing", "Higher quality"], ""),
    ("Elastic demand means quantity...", "Reacts a lot to price", ["Ignores price", "Never changes", "Only rises"], ""),
    ("GDP measures...", "Value of final goods made in a country", ["Total wealth", "Only exports", "Government debt"], "Per period."),
    ("Inflation is...", "A rise in the general price level", ["One price rising", "Falling GDP", "Rising jobs"], ""),
    ("Comparative advantage means...", "Lower opportunity cost", ["More output", "Bigger factories", "Lower wages only"], ""),
    ("A monopoly has...", "One seller", ["Many sellers", "Two equal sellers", "Free entry"], ""),
    ("Factory pollution harming neighbors is a...", "Negative externality", ["Public good", "Subsidy", "Monopoly"], ""),
    ("Fiscal policy tools are...", "Spending and taxes", ["Interest rates", "Tariffs only", "Exchange rates"], ""),
    ("Unemployment rate = ?", "Unemployed / labor force", ["Unemployed / population", "Employed / labor force", "Jobs / people"], ""),
    ("Qd = 100 - 2P, Qs = 20 + 2P. Equilibrium P?", "20", ["10", "30", "40"], "80 = 4P."),
]

ACCT_1 = [
    ("The accounting equation is...", "Assets = Liabilities + Equity", ["Assets = Revenue - Expenses", "Equity = Assets + Liabilities", "Liabilities = Assets + Equity"], ""),
    ("A debit increases which account?", "Asset", ["Liability", "Equity", "Revenue"], "Also expenses."),
    ("Accrual accounting records revenue when...", "It is earned", ["Cash is banked", "Budgeted", "Ordered"], ""),
    ("The balance sheet shows...", "Position at one date", ["Profit over a year", "Cash only", "Taxes owed"], "A snapshot."),
    ("Net income = ?", "Revenue - Expenses", ["Assets - Liabilities", "Cash in - cash out", "Revenue + Expenses"], ""),
    ("Revenue 500, expenses 320. Net income?", "180", ["820", "320", "500"], ""),
    ("Assets 800, liabilities 300. Equity?", "500", ["1,100", "300", "800"], ""),
    ("Accounts receivable is a(n)...", "Asset", ["Liability", "Expense", "Equity"], "Money customers owe."),
    ("Depreciation...", "Spreads cost over useful life", ["Is a cash payment", "Raises equity", "Is a tax"], ""),
    ("A trial balance checks that...", "Debits = Credits", ["Profit is positive", "Cash is collected", "Taxes are paid"], ""),
    ("FIFO uses which costs first?", "Oldest", ["Newest", "Average", "Highest"], "First in, first out."),
    ("Cash received in advance is a(n)...", "Liability", ["Asset", "Revenue", "Expense"], "Service still owed."),
    ("Sales 500, cost of goods sold 300. Gross profit?", "200", ["800", "300", "500"], ""),
    ("Cash flow statement has 3 parts:", "Operating, investing, financing", ["Debit, credit, balance", "Assets, debts, equity", "Past, now, future"], ""),
]

QUIZ_BANKS = {
    "calc_b1": ("Calculus B I", CALC_B1),
    "phys_b1": ("General Physics B I", PHYS_B1),
    "i2p_1": ("Intro to Programming (Python)", I2P_1),
    "logic": ("Logic Design", LOGIC),
    "discrete": ("Discrete Mathematics", DISCRETE),
    "zh_basic1": ("Mandarin Basic I", ZH_BASIC1),
    "chem": ("General Chemistry (I)", CHEM),
    "econ": ("Principles of Economics", ECON),
    "acct_1": ("Principles of Accounting I", ACCT_1),
}

if __name__ == "__main__":
    total = 0
    for key, (name, bank) in QUIZ_BANKS.items():
        assert len(bank) == 14, (key, len(bank))
        for q, a, wrongs, hint in bank:
            assert len(wrongs) == 3 and a not in wrongs and len(set(wrongs)) == 3, (key, q)
        total += len(bank)
        print(f"{name}: {len(bank)}")
    print("Total:", total)
