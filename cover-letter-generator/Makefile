CXX      := g++
CXXFLAGS := -std=c++17 -Wall -Wextra -O2
LDFLAGS  := -lcurl
TARGET   := coverletter
SRC      := main.cpp
JSON_HPP := json.hpp
JSON_URL := https://github.com/nlohmann/json/releases/download/v3.11.3/json.hpp

.PHONY: all clean run

all: $(TARGET)

# Download nlohmann/json single-header if not present
$(JSON_HPP):
	@echo "Downloading nlohmann/json.hpp ..."
	curl -sL -o $(JSON_HPP) $(JSON_URL)
	@echo "Done."

$(TARGET): $(SRC) $(JSON_HPP)
	$(CXX) $(CXXFLAGS) -o $(TARGET) $(SRC) $(LDFLAGS)
	@echo "Build complete: ./$(TARGET)"

run: $(TARGET)
	./$(TARGET)

clean:
	rm -f $(TARGET) $(JSON_HPP)
