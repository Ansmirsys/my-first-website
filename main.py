import streamlit as st

# TEMPORARY PLACEHOLDERS (Replace with teammate imports later)


def mock_search_books(query: str) -> list[dict]:
    """Placeholder for Partner 2's OpenLibraryClient.search_books()"""
    return [
{
"title": f"{query.title()} — Sample Book 1",
"author": "Jane Doe",
"year": "2023",
"isbn": "9780134685991",
},
{
"title": f"Mastering {query.title()}",
"author": "John Smith",
"year": "2021",
"isbn": "9781492056355",
},
]
def mock_generate_guide(title: str, author: str) -> dict:
    """Placeholder for Partner 3's ReadingGuideGenerator.generate()"""
    return {
"summary": f"A practical overview of '{title}' by {author}, covering core ideas and real-world applications.",
"themes": ["Curiosity & Learning", "Problem Solving", "Practical Mastery"],
"discussion_questions": [
f"What is the central message of {title}?",
"Which chapter or concept can you apply right away?",
],
}

# STREAMLIT APP UI (Your Group Lead Interface)

st.set_page_config(
page_title="Book Discovery & Reading Companion",
page_icon="📚",
layout="wide",
)
if "reading_list" not in st.session_state:
    st.session_state.reading_list = []
if "search_results" not in st.session_state:
    st.session_state.search_results = []
st.title("📚 Book Discovery & Reading Companion")
st.caption("Search books, generate AI reading guides, and track your personal reading list.")
page = st.sidebar.radio(
"Navigate",
["🔍 Search Books", "🧠 AI Reading Guide", "📖 My Reading List"],
)

# PAGE 1: Search Books

if page == "🔍 Search Books":
    st.header("Search Books")
query = st.text_input(
"Enter book title, author, or topic:",
placeholder="e.g. Clean Code, Atomic Habits",
)
if st.button("Search"):
    if not query.strip():
        st.warning("Please enter a book title or author before searching.")
    else:
        st.session_state.search_results = mock_search_books(query.strip())

if st.session_state.search_results:
    st.success(f"Found {len(st.session_state.search_results)} result(s):")
    for idx, book in enumerate(st.session_state.search_results):
        with st.container(border=True):
            st.subheader(book["title"])
            st.write(
                f"**Author:** {book['author']} | **Year:** {book['year']} | ISBN: {book['isbn']}"
            )
            status = st.selectbox(
                "Reading Status",
                ["Want to Read", "Currently Reading", "Completed"],
                key=f"status_{idx}",
            )
            if st.button("➕ Save to Reading List", key=f"save_{idx}"):
                entry = {**book, "status": status}
                st.session_state.reading_list.append(entry)
                st.success(f"Saved '{book['title']}' ({status}) to your reading list!")

# PAGE 2: AI Reading Guide

elif page == "🧠 AI Reading Guide":
    st.header("AI Reading Guide Generator")
book_title = st.text_input("Book Title:", placeholder="e.g. Deep Work")
book_author = st.text_input("Author Name:", placeholder="e.g. Cal Newport")
if st.button("Generate Reading Guide"):
    if not book_title.strip():
        st.warning("Please enter a book title.")
    else:
        guide = mock_generate_guide(
            book_title.strip(),
            book_author.strip() or "Unknown Author",
        )
        st.subheader(f"Reading Guide: {book_title}")
        st.markdown(f"**Summary:** {guide['summary']}")

        st.markdown("**Key Themes:**")
        for theme in guide["themes"]:
            st.write(f"- {theme}")

        st.markdown("**Discussion Questions:**")
        for q in guide["discussion_questions"]:
            st.write(f"- {q}")

# PAGE 3: My Reading List

elif page == "📖 My Reading List":
    st.header("My Reading List")
if not st.session_state.reading_list:
    st.info("Your reading list is empty. Search for a book and click 'Save to Reading List'!")
else:
    st.dataframe(st.session_state.reading_list, use_container_width=True)