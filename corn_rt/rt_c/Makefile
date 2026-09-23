# ==========================================
# Static Library C Project Makefile
# ==========================================

# 1. Tool and Flag Definitions
CC       := gcc
AR       := ar
ARFLAGS  := rcs
CFLAGS   := -Wall -Wextra -Wpedantic -std=c11 -O2 -MMD -MP -Iinclude

# 2. Directory Structures
SRC_DIR  := src
BUILD_DIR:= build

# 3. Target Library Name (Now inside the build folder)
TARGET   := $(BUILD_DIR)/corn_rt.a

# 4. Source and Object File Tracking
SRCS     := $(wildcard $(SRC_DIR)/*.c)
OBJS     := $(patsubst $(SRC_DIR)/%.c,$(BUILD_DIR)/%.o,$(SRCS))
DEPS     := $(OBJS:.o=.d)

# 5. Default Target
.PHONY: all
all: $(TARGET)

# 6. Archive Step (Creates the .a file)
$(TARGET): $(OBJS)
	$(AR) $(ARFLAGS) $@ $^

# 7. Compilation Step (Builds .o files inside the build directory)
$(BUILD_DIR)/%.o: $(SRC_DIR)/%.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c -o $@ $<

# 8. Ensure Build Directory Exists
$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

# 9. Include Auto-Generated Dependency Files
-include $(DEPS)

# 10. Automatically Remove Intermediate Object/Dependency Files
.INTERMEDIATE: $(OBJS) $(DEPS)

# 11. Clean Up Target
.PHONY: clean
clean:
	rm -rf $(BUILD_DIR)
