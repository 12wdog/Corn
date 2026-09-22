# Variables
CXX       := g++
CXXFLAGS  := -Wall -Wextra -std=c++17
SRC_DIR   := src
BUILD_DIR := build
TARGET    := $(BUILD_DIR)/my_program

# Find all .cpp files in the src directory
SRCS      := $(wildcard $(SRC_DIR)/*.cpp)
# Map source files to object files inside the build directory
OBJS      := $(SRCS:$(SRC_DIR)/%.cpp=$(BUILD_DIR)/%.o)

# Default target
.PHONY: all
all: $(TARGET)

# Rule to link the final executable
$(TARGET): $(OBJS)
	$(CXX) $(CXXFLAGS) $^ -o $@

# Rule to compile source files into object files
# Uses an "order-only prerequisite" (|) to ensure build directory exists first
$(BUILD_DIR)/%.o: $(SRC_DIR)/%.cpp | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) -c $< -o $@

# Rule to safely create the build directory
$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

# Clean target to remove the build directory and all its contents
.PHONY: clean
clean:
	rm -rf $(BUILD_DIR)
