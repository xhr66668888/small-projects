# Cover Letter Generator

A C++ CLI tool that generates tailored LaTeX cover letters by calling MiniMax AI API.

## Prerequisites

- **macOS / Linux** with a C++17 compiler (`g++` or `clang++`)
- **libcurl** development headers (pre-installed on macOS)
- **MiniMax API key** — get one at [platform.minimax.io](https://platform.minimax.io)
- **pdflatex** (optional, for compiling the generated `.tex` file)

## Quick Start

```bash
# 1. Clone / navigate to this directory
cd cover-letter-generator

# 2. Set your API key (pick one method)
export MINIMAX_API_KEY="your-api-key-here"
# — OR — create a .env file:
echo 'MINIMAX_API_KEY=your-api-key-here' > .env

# 3. Build (auto-downloads nlohmann/json on first run)
make

# 4. Run
./coverletter
```

## Usage

The program will prompt you for:

1. **Company Name** — e.g. `Goldman Sachs`
2. **Position Title** — e.g. `Quantitative Analyst Intern`
3. **Job Requirements** — paste the requirements, then press **Enter twice** to finish

It will then call MiniMax AI to generate a professional cover letter in LaTeX format, display it in the terminal, and save it as `cover_letter_<company>.tex`.

## Compile the LaTeX Output

```bash
pdflatex cover_letter_Goldman_Sachs.tex
```

## Project Structure

```
cover-letter-generator/
├── main.cpp        # Main program source
├── Makefile        # Build system
├── json.hpp        # nlohmann/json (auto-downloaded)
├── .env            # Your API key (create this yourself)
└── README.md       # This file
```

## Notes

- The generated cover letter is always in **English**.
- Your resume is embedded in the source code — edit the `RESUME` constant in `main.cpp` to update it.
- The system prompt enforces human-like writing style with no AI clichés.
