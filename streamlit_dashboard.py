import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from collections import Counter
import re
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Reddit Assistive Tech Analysis",
    page_icon="♿",
    layout="wide"
)

# Custom CSS
st.markdown("""
    <style>
    .main {
        padding: 0rem 1rem;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 5px;
    }
    </style>
    """, unsafe_allow_html=True)

@st.cache_data
def load_data(posts_file, comments_file=None):
    """Load data from CSV or JSON files."""
    try:
        if posts_file.name.endswith('.csv'):
            posts_df = pd.read_csv(posts_file)
        else:
            posts_df = pd.read_json(posts_file)
        
        comments_df = None
        if comments_file is not None:
            if comments_file.name.endswith('.csv'):
                comments_df = pd.read_csv(comments_file)
            else:
                comments_df = pd.read_json(comments_file)
        
        # Convert timestamp to datetime
        if 'timestamp' in posts_df.columns:
            posts_df['timestamp'] = pd.to_datetime(posts_df['timestamp'])
            posts_df['date'] = posts_df['timestamp'].dt.date
        
        return posts_df, comments_df
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None, None

def extract_keywords(df):
    """Extract individual keywords from matched_keywords column."""
    keywords = []
    for kw_string in df['matched_keywords'].dropna():
        keywords.extend([k.strip() for k in kw_string.split(',')])
    return keywords

def create_keyword_metrics(df):
    """Create keyword statistics."""
    keywords = extract_keywords(df)
    keyword_counts = Counter(keywords)
    
    # Calculate upvotes per keyword
    keyword_upvotes = {}
    for kw in keyword_counts.keys():
        mask = df['matched_keywords'].str.contains(kw, case=False, na=False)
        keyword_upvotes[kw] = df[mask]['upvotes'].sum()
    
    return keyword_counts, keyword_upvotes

def plot_keyword_distribution(keyword_counts):
    """Create bar chart for keyword distribution."""
    df_kw = pd.DataFrame(keyword_counts.most_common(), columns=['Keyword', 'Count'])
    
    fig = px.bar(
        df_kw, 
        x='Keyword', 
        y='Count',
        title='Post Distribution by Keyword',
        labels={'Count': 'Number of Posts'},
        color='Count',
        color_continuous_scale='Viridis'
    )
    fig.update_layout(xaxis_tickangle=-45, height=500)
    return fig

def plot_keyword_upvotes(keyword_upvotes):
    """Create bar chart for upvotes by keyword."""
    df_upvotes = pd.DataFrame(
        sorted(keyword_upvotes.items(), key=lambda x: x[1], reverse=True),
        columns=['Keyword', 'Total Upvotes']
    )
    
    fig = px.bar(
        df_upvotes,
        x='Keyword',
        y='Total Upvotes',
        title='Total Upvotes by Keyword',
        color='Total Upvotes',
        color_continuous_scale='Blues'
    )
    fig.update_layout(xaxis_tickangle=-45, height=500)
    return fig

def plot_subreddit_distribution(df):
    """Create pie chart for subreddit distribution."""
    subreddit_counts = df['subreddit'].value_counts()
    
    fig = px.pie(
        values=subreddit_counts.values,
        names=subreddit_counts.index,
        title='Post Distribution by Subreddit',
        hole=0.4
    )
    fig.update_traces(textposition='inside', textinfo='percent+label')
    return fig

def plot_timeline(df):
    """Create timeline of posts."""
    if 'date' not in df.columns:
        return None
    
    daily_counts = df.groupby('date').size().reset_index(name='count')
    
    fig = px.line(
        daily_counts,
        x='date',
        y='count',
        title='Posts Over Time',
        labels={'date': 'Date', 'count': 'Number of Posts'},
        markers=True
    )
    fig.update_layout(height=400)
    return fig

def create_wordcloud(text_data):
    """Create word cloud from text data."""
    text = ' '.join(text_data)
    
    # Remove common words
    stopwords = set(['the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                     'of', 'with', 'is', 'was', 'are', 'be', 'have', 'has', 'had', 'it',
                     'this', 'that', 'from', 'as', 'by'])
    
    wordcloud = WordCloud(
        width=800,
        height=400,
        background_color='white',
        stopwords=stopwords,
        colormap='viridis',
        max_words=100
    ).generate(text)
    
    return wordcloud

def plot_upvotes_distribution(df):
    """Create histogram of upvote distribution."""
    fig = px.histogram(
        df,
        x='upvotes',
        nbins=50,
        title='Distribution of Post Upvotes',
        labels={'upvotes': 'Number of Upvotes'},
        color_discrete_sequence=['#636EFA']
    )
    fig.update_layout(height=400)
    return fig

def create_top_posts_table(df, n=10):
    """Create table of top posts."""
    top_posts = df.nlargest(n, 'upvotes')[['title', 'subreddit', 'upvotes', 'num_comments', 'matched_keywords']]
    return top_posts

def plot_keyword_heatmap(df):
    """Create heatmap of keywords across subreddits."""
    # Extract keywords and create matrix
    subreddits = df['subreddit'].unique()
    keywords_list = []
    for kw_string in df['matched_keywords'].dropna():
        keywords_list.extend([k.strip() for k in kw_string.split(',')])
    keywords_unique = list(set(keywords_list))
    
    # Create matrix
    matrix_data = []
    for keyword in keywords_unique:
        row = []
        for subreddit in subreddits:
            mask = (df['subreddit'] == subreddit) & (df['matched_keywords'].str.contains(keyword, case=False, na=False))
            count = mask.sum()
            row.append(count)
        matrix_data.append(row)
    
    fig = go.Figure(data=go.Heatmap(
        z=matrix_data,
        x=subreddits,
        y=keywords_unique,
        colorscale='Viridis',
        text=matrix_data,
        texttemplate='%{text}',
        textfont={"size": 10}
    ))
    
    fig.update_layout(
        title='Keyword Distribution Across Subreddits',
        xaxis_title='Subreddit',
        yaxis_title='Keyword',
        height=500
    )
    
    return fig

# ========================================
# STREAMLIT APP
# ========================================

def main():
    st.title("♿ Reddit Assistive Technology Analysis Dashboard")
    st.markdown("---")
    
    # Sidebar for file upload
    st.sidebar.header("📁 Upload Data Files")
    posts_file = st.sidebar.file_uploader(
        "Upload Posts CSV/JSON",
        type=['csv', 'json'],
        help="Upload the posts data file generated by the scraper"
    )
    
    comments_file = st.sidebar.file_uploader(
        "Upload Comments CSV/JSON (Optional)",
        type=['csv', 'json'],
        help="Upload the comments data file (optional)"
    )
    
    if posts_file is not None:
        # Load data
        posts_df, comments_df = load_data(posts_file, comments_file)
        
        if posts_df is not None:
            # Sidebar filters
            st.sidebar.markdown("---")
            st.sidebar.header("🔍 Filters")
            
            # Subreddit filter
            subreddits = ['All'] + sorted(posts_df['subreddit'].unique().tolist())
            selected_subreddit = st.sidebar.selectbox("Select Subreddit", subreddits)
            
            # Keyword filter
            all_keywords = list(set(extract_keywords(posts_df)))
            selected_keywords = st.sidebar.multiselect(
                "Filter by Keywords",
                all_keywords,
                default=[]
            )
            
            # Apply filters
            filtered_df = posts_df.copy()
            if selected_subreddit != 'All':
                filtered_df = filtered_df[filtered_df['subreddit'] == selected_subreddit]
            
            if selected_keywords:
                mask = filtered_df['matched_keywords'].apply(
                    lambda x: any(kw in str(x) for kw in selected_keywords)
                )
                filtered_df = filtered_df[mask]
            
            # Main dashboard
            st.header("📊 Overview")
            
            # Key metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Posts", len(filtered_df))
            
            with col2:
                st.metric("Total Upvotes", filtered_df['upvotes'].sum())
            
            with col3:
                st.metric("Total Comments", filtered_df['num_comments'].sum())
            
            with col4:
                st.metric("Avg Upvotes/Post", f"{filtered_df['upvotes'].mean():.1f}")
            
            st.markdown("---")
            
            # Tabs for different visualizations
            tab1, tab2, tab3, tab4, tab5 = st.tabs([
                "📈 Keyword Analysis",
                "🌐 Subreddit Analysis",
                "⏰ Timeline",
                "☁️ Word Cloud",
                "📋 Top Posts"
            ])
            
            with tab1:
                st.subheader("Keyword Analysis")
                
                keyword_counts, keyword_upvotes = create_keyword_metrics(filtered_df)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    fig1 = plot_keyword_distribution(keyword_counts)
                    st.plotly_chart(fig1, use_container_width=True)
                
                with col2:
                    fig2 = plot_keyword_upvotes(keyword_upvotes)
                    st.plotly_chart(fig2, use_container_width=True)
                
                # Heatmap
                st.subheader("Keyword-Subreddit Heatmap")
                fig_heatmap = plot_keyword_heatmap(filtered_df)
                st.plotly_chart(fig_heatmap, use_container_width=True)
            
            with tab2:
                st.subheader("Subreddit Distribution")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    fig3 = plot_subreddit_distribution(filtered_df)
                    st.plotly_chart(fig3, use_container_width=True)
                
                with col2:
                    # Subreddit statistics table
                    st.write("**Subreddit Statistics**")
                    subreddit_stats = filtered_df.groupby('subreddit').agg({
                        'post_id': 'count',
                        'upvotes': 'sum',
                        'num_comments': 'sum'
                    }).reset_index()
                    subreddit_stats.columns = ['Subreddit', 'Posts', 'Total Upvotes', 'Total Comments']
                    st.dataframe(subreddit_stats, use_container_width=True)
            
            with tab3:
                st.subheader("Posts Timeline")
                
                timeline_fig = plot_timeline(filtered_df)
                if timeline_fig:
                    st.plotly_chart(timeline_fig, use_container_width=True)
                else:
                    st.info("Timeline data not available")
                
                # Upvote distribution
                st.subheader("Upvote Distribution")
                upvote_fig = plot_upvotes_distribution(filtered_df)
                st.plotly_chart(upvote_fig, use_container_width=True)
            
            with tab4:
                st.subheader("Word Cloud from Post Titles")
                
                if not filtered_df.empty:
                    wordcloud = create_wordcloud(filtered_df['title'].dropna().tolist())
                    
                    fig, ax = plt.subplots(figsize=(12, 6))
                    ax.imshow(wordcloud, interpolation='bilinear')
                    ax.axis('off')
                    st.pyplot(fig)
                    
                    # Also create word cloud from post bodies if available
                    if 'body' in filtered_df.columns and filtered_df['body'].notna().any():
                        st.subheader("Word Cloud from Post Bodies")
                        bodies = filtered_df['body'].dropna().tolist()
                        if bodies:
                            wordcloud_body = create_wordcloud(bodies)
                            fig2, ax2 = plt.subplots(figsize=(12, 6))
                            ax2.imshow(wordcloud_body, interpolation='bilinear')
                            ax2.axis('off')
                            st.pyplot(fig2)
                else:
                    st.info("No data available for word cloud")
            
            with tab5:
                st.subheader("Top Posts by Upvotes")
                
                top_n = st.slider("Number of posts to display", 5, 50, 10)
                top_posts = create_top_posts_table(filtered_df, top_n)
                
                st.dataframe(
                    top_posts,
                    use_container_width=True,
                    column_config={
                        "title": st.column_config.TextColumn("Title", width="large"),
                        "url": st.column_config.LinkColumn("Link")
                    }
                )
            
            # Comments analysis (if available)
            if comments_df is not None and not comments_df.empty:
                st.markdown("---")
                st.header("💬 Comments Analysis")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric("Total Comments Analyzed", len(comments_df))
                
                with col2:
                    st.metric("Avg Comment Upvotes", f"{comments_df['upvotes'].mean():.1f}")
                
                # Top comments
                st.subheader("Top Comments by Upvotes")
                top_comments = comments_df.nlargest(10, 'upvotes')[
                    ['comment_text', 'author', 'upvotes', 'matched_keywords']
                ]
                st.dataframe(top_comments, use_container_width=True)
            
            # Raw data viewer
            st.markdown("---")
            st.header("🔍 Raw Data Explorer")
            
            if st.checkbox("Show raw posts data"):
                st.dataframe(filtered_df, use_container_width=True)
                
                # Download button
                csv = filtered_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Download Filtered Data as CSV",
                    data=csv,
                    file_name=f"filtered_posts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime='text/csv'
                )
            
            if comments_df is not None and st.checkbox("Show raw comments data"):
                st.dataframe(comments_df, use_container_width=True)
                
                csv_comments = comments_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Download Comments Data as CSV",
                    data=csv_comments,
                    file_name=f"filtered_comments_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime='text/csv'
                )
        
        else:
            st.error("Failed to load data. Please check your file format.")
    
    else:
        # Welcome screen
        st.info("👈 Please upload your Reddit data files using the sidebar to begin analysis.")
        
        st.markdown("""
        ### How to use this dashboard:
        
        1. **Upload Data**: Use the sidebar to upload your posts CSV/JSON file (required) and comments file (optional)
        2. **Apply Filters**: Select specific subreddits or keywords to focus your analysis
        3. **Explore Tabs**: Navigate through different visualizations:
           - **Keyword Analysis**: See which assistive tech topics are most discussed
           - **Subreddit Analysis**: Compare activity across different communities
           - **Timeline**: Track post frequency over time
           - **Word Cloud**: Visualize common terms and themes
           - **Top Posts**: View the most popular posts
        
        ### Features:
        - 📊 Interactive charts and graphs
        - 🔍 Filterable data views
        - 📥 Export filtered data
        - 💬 Comment analysis (if data available)
        - ☁️ Word cloud generation
        
        ### Supported Keywords:
        - Keyboard accessibility
        - Switch control
        - Adaptive mouse
        - Trackpad gestures
        - Eye-tracking
        - Voice control
        """)

if __name__ == "__main__":
    main()