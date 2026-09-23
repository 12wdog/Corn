#include "../include/rt.h"
#include <sys/mman.h>


#define ALIGNMENT 16
#define MEM_PAGE_SIZE 4096


#define ALIGN(size) (((size) + (ALIGNMENT - 1)) & ~(ALIGNMENT - 1))
#define PAGE_ALIGN(size) (((size) + (MEM_PAGE_SIZE - 1)) & ~(MEM_PAGE_SIZE - 1))


#define FLAG_BITS       4
#define FLAG_MASK       ((size_t)0xF)
#define ALLOCATED_FLAG  ((size_t)0x1)


typedef size_t Header;
typedef Header Footer;


typedef struct FreeNode FreeNode;

struct FreeNode {
    FreeNode *prev;
    FreeNode *next;
};


typedef struct {
    size_t avail_size;
    Header head;
    Footer foot;
} Sentinel;


static FreeNode *free_list_head = NULL;
static size_t num_pages = 0;


static void *first_page = NULL;


#define BLOCK_OVERHEAD (sizeof(Header) + sizeof(Footer))
#define MIN_FREE_PAYLOAD (sizeof(FreeNode))
#define MIN_FREE_BLOCK_SIZE (BLOCK_OVERHEAD + MIN_FREE_PAYLOAD)


#define SENTINEL_SIZE (sizeof(Header) + sizeof(Footer))


static inline size_t get_size(const Header *header)
{
    return *header >> FLAG_BITS;
}


static inline void set_size(Header *header, size_t size)
{
    size_t flags = *header & FLAG_MASK;

    *header = (size << FLAG_BITS) | flags;
}


static inline int is_allocated(const Header *header)
{
    return (*header & ALLOCATED_FLAG) != 0;
}


static inline void set_allocated(Header *header)
{
    *header |= ALLOCATED_FLAG;
}


static inline void set_free(Header *header)
{
    *header &= ~ALLOCATED_FLAG;
}


static void initialize_block(Header *header, size_t size, int allocated)
{
    Footer *footer;

    *header = 0;

    set_size(header, size);

    if (allocated) 
        set_allocated(header);
    else 
        set_free(header);
    

    footer = (Footer *)((char *)header + size - sizeof(Footer));

    *footer = *header;
}


/*
 * -------------------------
 * Block address helpers
 * -------------------------
 */

static inline Header *header_from_payload(void *payload)
{
    return (Header *)((char *)payload - sizeof(Header));
}


static inline void *payload_from_header(Header *header)
{
    return (void *)((char *)header + sizeof(Header));
}


static inline Footer *footer_from_header(Header *header)
{
    return (Footer *)((char *)header + get_size(header) - sizeof(Footer));
}


static inline Header *next_block(Header *header)
{
    return (Header *)((char *)header + get_size(header));
}


static Header *previous_block(Header *header)
{
    Footer *previous_footer;
    size_t previous_size;

    previous_footer = (Footer *)((char *)header - sizeof(Footer));

    previous_size = get_size(previous_footer);

    return (Header *)((char *)header - previous_size);
}


/*
 * -------------------------
 * Free-list helpers
 * -------------------------
 */

static void insert_free_block(Header *header)
{
    FreeNode *node = (FreeNode *)payload_from_header(header);

    node->prev = NULL;
    node->next = free_list_head;

    if (free_list_head != NULL) 
        free_list_head->prev = node;

    free_list_head = node;
}


static void remove_free_block(Header *header)
{
    FreeNode *node = (FreeNode *)payload_from_header(header);

    if (node->prev != NULL) 
        node->prev->next = node->next;
    else
        free_list_head = node->next;

    if (node->next != NULL) {
        node->next->prev = node->prev;
    }

    node->prev = NULL;
    node->next = NULL;
}


static Header *find_free_block(size_t required_size)
{
    FreeNode *node = free_list_head;

    while (node != NULL) {
        Header *header = header_from_payload(node);

        if (get_size(header) >= required_size) 
            return header;

        node = node->next;
    }

    return NULL;
}


/*
 * -------------------------
 * Block operations
 * -------------------------
 */

static int can_split(Header *header, size_t requested_size)
{
    size_t block_size = get_size(header);
    size_t remainder_size = block_size - requested_size;

    return remainder_size >= MIN_FREE_BLOCK_SIZE;
}


static Header *split_block(Header *header, size_t requested_size)
{
    size_t original_size = get_size(header);
    size_t remainder_size = original_size - requested_size;

    initialize_block(header, requested_size, 1);

    Header *remainder = next_block(header);

    initialize_block(remainder, remainder_size, 0);

    return remainder;
}


static void allocate_block(Header *header, size_t requested_size)
{
    size_t block_size = get_size(header);

    remove_free_block(header);

    if (can_split(header, requested_size)) {
        Header *remainder;

        remainder = split_block(header, requested_size);

        insert_free_block(remainder);
        return;
    }

    /*
     * The entire free block is consumed.
     * Keep its original size rather than shrinking it.
     */
    initialize_block(header, block_size, 1);
}


static Header *merge_blocks(Header *left, Header *right)
{
    size_t combined_size;

    combined_size = get_size(left) + get_size(right);

    initialize_block(left, combined_size, 0);

    return left;
}


static Header *coalesce(Header *header)
{
    Header *previous = previous_block(header);
    Header *next = next_block(header);

    if (!is_allocated(previous)) {
        remove_free_block(previous);

        header = merge_blocks(previous, header);
    }

    if (!is_allocated(next)) {
        remove_free_block(next);

        header = merge_blocks(header, next);
    }

    return header;
}


/*
 * -------------------------
 * Page helpers
 * -------------------------
 */

static size_t calculate_page_size(size_t required_block_size)
{
    size_t required_size;

    /*
     * A page needs room for:
     *
     *   sentinel
     *   requested block
     *   terminator
     */
    required_size = sizeof(Sentinel) + required_block_size + sizeof(Footer);

    /*
     * The first page is at least one system page.
     * Additional pages retain the old allocator's strategy of
     * providing substantially more space than the immediate request.
     */
    if (num_pages == 0) {
        return PAGE_ALIGN(required_size);
    }

    required_size *= 42;

    size_t page_size = PAGE_ALIGN(required_size);

    size_t minimum_page_size = 2 * MEM_PAGE_SIZE;

    if (page_size < minimum_page_size)
        page_size = minimum_page_size;

    return page_size;
}


static Header *create_page(size_t required_block_size)
{
    size_t map_size;
    char *map;

    map_size = calculate_page_size(required_block_size);

    map = mmap(
        NULL,
        map_size,
        PROT_READ | PROT_WRITE,
        MAP_PRIVATE | MAP_ANONYMOUS,
        -1,
        0
    );

    if (map == MAP_FAILED) return NULL;

    /*
     * Beginning sentinel.
     */
    Sentinel *sentinel = (Sentinel *)map;

    sentinel->avail_size = map_size - sizeof(Sentinel) - sizeof(Footer);

    sentinel->head = 0;
    sentinel->foot = 0;

    set_size(&sentinel->head, SENTINEL_SIZE);
    set_allocated(&sentinel->head);

    set_size(&sentinel->foot, SENTINEL_SIZE);
    set_allocated(&sentinel->foot);

    /*
     * Ending terminator.
     */
    Footer *terminator = (Footer *)(map + map_size - sizeof(Footer));

    *terminator = 0;

    set_size(terminator, sizeof(Header));
    set_allocated(terminator);

    /*
     * Initial free block.
     */
    Header *first_header = (Header *)(map + sizeof(Sentinel));

    size_t block_size = sentinel->avail_size;

    initialize_block(first_header, block_size, 0);

    insert_free_block(first_header);

    if (first_page == NULL)
        first_page = map;

    num_pages++;

    return first_header;
}


/*
 * A block occupies the entire usable portion of its page when
 * its neighbors are the beginning sentinel and ending terminator.
 */
static int is_entire_page_free(Header *header)
{
    Header *previous = previous_block(header);
    Header *next = next_block(header);

    return get_size(previous) == SENTINEL_SIZE
        && get_size(next) == sizeof(Header);
}


static void release_page(Header *header)
{
    Header *sentinel_header;
    Sentinel *sentinel;
    size_t map_size;

    sentinel_header = previous_block(header);

    sentinel = (Sentinel *)((char *)sentinel_header - sizeof(size_t));

    map_size = sentinel->avail_size + sizeof(Sentinel) + sizeof(Footer);

    remove_free_block(header);

    munmap(sentinel, map_size);

    num_pages--;
}


static void maybe_release_page(Header *header)
{
    if (num_pages <= 1)
        return;

    release_page(header);
}


/*
 * -------------------------
 * Public allocator API
 * -------------------------
 */

int CORN__RT_init(void)
{
    free_list_head = NULL;
    first_page = NULL;
    num_pages = 0;

    return create_page(MIN_FREE_BLOCK_SIZE) != NULL;
}


void* CORN__RT_new(size_t size)
{
    size_t block_size;
    Header *header;

    if (size == 0) return NULL;

    block_size = ALIGN(size + BLOCK_OVERHEAD);

    header = find_free_block(block_size);

    if (header == NULL) {
        header = create_page(block_size);

        if (header == NULL) return NULL;
    }

    allocate_block(header, block_size);

    return payload_from_header(header);
}


void CORN__RT_delete(void *ptr)
{
    Header *header;

    if (ptr == NULL) return;

    header = header_from_payload(ptr);

    set_free(header);
    *footer_from_header(header) = *header;

    header = coalesce(header);

    if (is_entire_page_free(header))
        maybe_release_page(header);
    else
        insert_free_block(header);
}