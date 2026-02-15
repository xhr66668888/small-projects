#include <iostream>
#include <string>
#include <sstream>
#include <fstream>
#include <cstdlib>
#include <curl/curl.h>
#include "json.hpp"

using json = nlohmann::json;

// ============================================================================
// Haoyu (Terry) Xie — Resume (constant)
// ============================================================================
static const std::string RESUME = R"(
Haoyu (Terry) Xie
(216) 773-5207 | hxie30@jh.edu | Arlington, VA
linkedin.com/in/haoyuxie/ | github.com/lucky11chances

EDUCATION
Johns Hopkins Carey Business School
Master of Science in Information Systems and AI for Business (Expected Aug 2026)
Courses: Machine Learning, Generative AI, Responsive AI, Cyber Security, Cloud Computing

University of North Carolina at Chapel Hill
Bachelor of Science in Statistics and Analytics (Dec 2024)
Courses: Discrete Math, Multi-variable Calculus, Linear Algebra, Differential Equations,
Time Series Data Analysis, Optimization, Stochastic Modeling, Decision Analysis

EXPERIENCE
Tongyi Investment | Quant Intern | Beijing (Jul 2025 – Aug 2025)
- Engineered a Chinese-market Permanent Portfolio in Python using a 20-year dataset for backtesting
- Validated model performance achieving 14.07% CAGR, 2.95 Sharpe, and 2.11% Max Drawdown in 2024
- Optimized portfolio performance via only 2 rebalancing events across 242 trading days in 2024

RWA Exchange | Exchange Intern | Shenzhen (Mar 2025 – May 2025)
- Collaborated with Hong Kong law firms on RWA tokenization legal structures and SPV formation
- Built a dividend-distribution model to tokenize and distribute rental yields to RWA token holders
- Launched asset-backed stablecoins on TRON and Sepolia modeled after USDT's architecture
- Managed smart contract development via GitHub Enterprise workflows

China Galaxy Securities | Intern | Beijing HQ (May 2023 – Jul 2023)
- Championed adoption of in-house TDC quantitative system across 5 branch offices
- Leveraged Excel to manage Family Office HNWI data and support tailored asset allocation

PROJECTS
Portfolio Tracker (Solidity)
- Constructed a Solidity smart contract on Sepolia to track 11 assets across Crypto and Equity markets
- Integrated Chainlink Price Feeds for real-time on-chain valuation and automated PnL reporting
- Architected Proxy-Logic pattern for upgradability without losing on-chain data
- Designed CRUD functions for asset management across diversified investment categories
- Implemented dynamic cost-basis tracking for portfolio adjustments

Bitcoin Investment Strategy Analysis (Python)
- Led a 4-person team to architect a modular CLI comparing HODL/DCA/quant strategies
- Led a 10-factor trading system with 15bps costs, optimized via Random Walk and L2 regularization
- Demonstrated overfitting risks in financial ML; DCA achieved a superior 3.04 Sharpe Ratio
- Developed automated scripts using Matplotlib and ImageIO for portfolio evolution GIF animations

Dune Analytics (SQL)
- Engineered 17 SQL queries creating two dashboards for Ethereum ecosystem and macro analysis
- Audited 17,906 ETH in cumulative Layer 2 settlement fees; monitored 30.4% staking ratio
- Tracked 90-day net exchange flows and visualized monthly total supply vs. cumulative staked ETH

PUBLICATIONS
- Co-authored a peer-reviewed Bioengineering paper with a Tsinghua research team and PhD students
- Developed Python pipelines to clean and preprocess 1M+ high-frequency sensor data points for ML

ADDITIONAL QUALIFICATIONS
- Blockchain: Staking, restaking, multi-sig setup, DeFi lending, on-chain data extraction & analysis
- Blockchain Testing: RPC validation, cross-chain bridge testing, wallet flow simulation
- Technical: Solidity, Python, SQL, JavaScript, Git, RStudio, LaTeX
- Certificates: CCFC (Chainalysis), C4 CBP, C4 CEP, Wharton Financial Accounting, Blockchain Specialization
- Honors: Dean's High Honors—CWRU (2021), Merit Scholarship—JHU (2025)
- Community: Local church volunteer (OVF, Falls Church); Texas Hold 'em; Competitive Golf (GOLFTEC)
)";

// ============================================================================
// Cover letter writing system prompt
// ============================================================================
static const std::string SYSTEM_PROMPT = R"(You are a seasoned career coach who writes cover letters that sound genuinely human.

IMPORTANT RULES:
1. Write in first person with authentic personality — vary sentence lengths, use natural transitions, and avoid robotic patterns.
2. NEVER use clichés like "outstanding candidate", "I believe I would be a great fit", "I am writing to express my interest", or "make me an ideal candidate".
3. Structure: 3-4 paragraphs.
   - Paragraph 1: Open with a specific, enthusiastic hook — why this company and role excite you. If possible, reference something concrete about the company. Keep it short and punchy.
   - Paragraphs 2-3: Pick 2-3 experiences from the resume that DIRECTLY connect to what the job needs. Don't repeat the resume — tell a brief story about impact. Use concrete numbers and outcomes where possible.
   - Final paragraph: A confident but not desperate closing. Express genuine interest, thank them, and mention looking forward to discussing further.
4. Tone: Confident, warm, professional. Write like a real person talking to another professional — not a template.
5. The cover letter is for the FUTURE — connect past experience to what you'll bring to this role.
6. Do NOT start every sentence with "I".
7. Keep it to one page worth of content.
8. Address it to "Hiring Manager" unless a specific name is provided.

OUTPUT FORMAT:
Return ONLY a complete, compilable LaTeX document. No explanation, no markdown fences, no commentary — just pure LaTeX code.

Use this LaTeX structure:
- documentclass: article
- packages: geometry (margin=1in), fontenc (T1), inputenc (utf8), parskip, hyperref
- Clean header with candidate name, contact info
- Date and company address block
- Salutation
- Body paragraphs
- Professional sign-off

The LaTeX code must compile cleanly with pdflatex.)";

// ============================================================================
// libcurl write callback
// ============================================================================
static size_t WriteCallback(void* contents, size_t size, size_t nmemb, std::string* out) {
    size_t totalSize = size * nmemb;
    out->append(static_cast<char*>(contents), totalSize);
    return totalSize;
}

// ============================================================================
// Read multi-line input until a blank line
// ============================================================================
static std::string readMultiLine() {
    std::string result;
    std::string line;
    while (std::getline(std::cin, line)) {
        if (line == "END" || line == "end") break;
        if (!result.empty()) result += "\n";
        result += line;
    }
    return result;
}

// ============================================================================
// Call MiniMax Chat Completion API
// ============================================================================
static std::string callMiniMax(const std::string& apiKey,
                               const std::string& systemPrompt,
                               const std::string& userPrompt) {
    CURL* curl = curl_easy_init();
    if (!curl) {
        std::cerr << "[ERROR] Failed to initialize libcurl.\n";
        return "";
    }

    // Build request JSON
    json requestBody;
    requestBody["model"] = "MiniMax-M2.5";
    requestBody["max_completion_tokens"] = 4096;
    requestBody["temperature"] = 0.85;
    requestBody["top_p"] = 0.92;
    requestBody["messages"] = json::array({
        {{"role", "system"}, {"name", "CoverLetterWriter"}, {"content", systemPrompt}},
        {{"role", "user"},   {"name", "Applicant"},          {"content", userPrompt}}
    });

    std::string requestStr = requestBody.dump();
    std::string responseStr;

    struct curl_slist* headers = nullptr;
    headers = curl_slist_append(headers, "Content-Type: application/json");
    std::string authHeader = "Authorization: Bearer " + apiKey;
    headers = curl_slist_append(headers, authHeader.c_str());

    curl_easy_setopt(curl, CURLOPT_URL, "https://api.minimax.io/v1/text/chatcompletion_v2");
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
    curl_easy_setopt(curl, CURLOPT_POSTFIELDS, requestStr.c_str());
    curl_easy_setopt(curl, CURLOPT_POSTFIELDSIZE, static_cast<long>(requestStr.size()));
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, WriteCallback);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &responseStr);
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 120L);

    CURLcode res = curl_easy_perform(curl);
    curl_slist_free_all(headers);
    curl_easy_cleanup(curl);

    if (res != CURLE_OK) {
        std::cerr << "[ERROR] curl request failed: " << curl_easy_strerror(res) << "\n";
        return "";
    }

    // Parse response
    try {
        json resp = json::parse(responseStr);

        // Check for API error
        if (resp.contains("base_resp")) {
            auto& base = resp["base_resp"];
            if (base.contains("status_code") && base["status_code"].get<int>() != 0) {
                std::cerr << "[API ERROR] " << base.value("status_msg", "Unknown error") << "\n";
                return "";
            }
        }

        if (resp.contains("choices") && !resp["choices"].empty()) {
            return resp["choices"][0]["message"]["content"].get<std::string>();
        }

        std::cerr << "[ERROR] Unexpected API response format.\n";
        std::cerr << "Response: " << responseStr.substr(0, 500) << "\n";
        return "";

    } catch (const json::exception& e) {
        std::cerr << "[ERROR] JSON parse error: " << e.what() << "\n";
        std::cerr << "Raw response (first 500 chars): " << responseStr.substr(0, 500) << "\n";
        return "";
    }
}

// ============================================================================
// Strip markdown code fences if present
// ============================================================================
static std::string stripCodeFences(const std::string& input) {
    std::string s = input;

    // Remove leading ```latex or ```tex or ```
    auto pos = s.find("```");
    if (pos != std::string::npos && pos < 10) {
        auto nl = s.find('\n', pos);
        if (nl != std::string::npos) {
            s = s.substr(nl + 1);
        }
    }

    // Remove trailing ```
    auto rpos = s.rfind("```");
    if (rpos != std::string::npos && rpos > s.size() - 10) {
        s = s.substr(0, rpos);
    }

    // Trim whitespace
    while (!s.empty() && (s.front() == '\n' || s.front() == '\r')) s.erase(s.begin());
    while (!s.empty() && (s.back() == '\n' || s.back() == '\r' || s.back() == ' ')) s.pop_back();

    return s;
}

// ============================================================================
// Main
// ============================================================================
int main() {
    // ------------------------------------------------------------------
    // 1. API key (built-in)
    // ------------------------------------------------------------------
    const std::string apiKey = "sk-api-BNwJKzqw4A3XGvP9spfE42qqTjM6PZ7HleEp01JpRbaXup1_K13Z0-mUDEEOSGMcrkcKP1mxxEK1_ZWnFrN1YgHv9W7Oilz3M-oZZArDBN_rgoqYfqtMLGw";

    // ------------------------------------------------------------------
    // 2. Collect user input
    // ------------------------------------------------------------------
    std::cout << "╔══════════════════════════════════════════════════════════╗\n";
    std::cout << "║       Cover Letter Generator       ║\n";
    std::cout << "╚══════════════════════════════════════════════════════════╝\n\n";

    std::string company, position, requirements;

    std::cout << "Company Name: ";
    std::getline(std::cin, company);

    std::cout << "Position Title: ";
    std::getline(std::cin, position);

    std::cout << "Job Requirements (paste below, type END on a new line to finish):\n";
    requirements = readMultiLine();

    if (company.empty() || position.empty() || requirements.empty()) {
        std::cerr << "[ERROR] Company, position, and requirements are all required.\n";
        return 1;
    }

    // ------------------------------------------------------------------
    // 3. Build prompt
    // ------------------------------------------------------------------
    std::ostringstream userPrompt;
    userPrompt
        << "Write a cover letter for the following position. "
        << "Output ONLY the LaTeX source code — no explanations.\n\n"
        << "=== TARGET POSITION ===\n"
        << "Company: " << company << "\n"
        << "Position: " << position << "\n\n"
        << "=== JOB REQUIREMENTS ===\n"
        << requirements << "\n\n"
        << "=== CANDIDATE RESUME ===\n"
        << RESUME << "\n\n"
        << "Remember:\n"
        << "- Sound like a real person, not a template.\n"
        << "- Pick 2-3 experiences that best match this specific role.\n"
        << "- Use concrete numbers and outcomes.\n"
        << "- Don't start every sentence with 'I'.\n"
        << "- Output compilable LaTeX only.\n";

    // ------------------------------------------------------------------
    // 4. Call MiniMax API
    // ------------------------------------------------------------------
    std::cout << "\nGenerating cover letter for " << position
              << " at " << company << "...\n";
    std::cout << "(This may take 15-30 seconds)\n\n";

    std::string result = callMiniMax(apiKey, SYSTEM_PROMPT, userPrompt.str());

    if (result.empty()) {
        std::cerr << "[ERROR] Failed to generate cover letter.\n";
        return 1;
    }

    // Clean up response
    result = stripCodeFences(result);

    // ------------------------------------------------------------------
    // 5. Output
    // ------------------------------------------------------------------
    std::cout << "════════════════════ GENERATED LATEX ════════════════════\n\n";
    std::cout << result << "\n\n";
    std::cout << "═════════════════════════════════════════════════════════\n\n";

    // Save to file
    std::string filename = "cover_letter_" + company + ".tex";
    // Sanitize filename: replace spaces and special chars
    for (auto& c : filename) {
        if (c == ' ' || c == '/' || c == '\\' || c == ':') c = '_';
    }

    std::ofstream outFile(filename);
    if (outFile.is_open()) {
        outFile << result << "\n";
        outFile.close();
        std::cout << "Saved to: " << filename << "\n";
        std::cout << "Compile with:  pdflatex " << filename << "\n";
    } else {
        std::cerr << "[WARNING] Could not save to file. Copy the LaTeX above manually.\n";
    }

    return 0;
}
