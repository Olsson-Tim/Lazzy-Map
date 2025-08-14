import pandas as pd
import folium
from folium import plugins
import numpy as np
from datetime import datetime
import argparse
import os

def read_excel_data(file_path, sheet_name=None):
    """
    Read Excel file and extract timestamp and coordinate data
    
    Args:
        file_path (str): Path to Excel file
        sheet_name (str): Sheet name (optional, uses first sheet if None)
    
    Returns:
        pandas.DataFrame: DataFrame with cleaned data
    """
    try:
        # Read Excel file
        if sheet_name:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
        else:
            df = pd.read_excel(file_path)
        
        # If it's actually a CSV file with semicolon separators (common in European Excel exports)
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path, sep=';', decimal=',')
        elif file_path.endswith('.txt'):
            df = pd.read_csv(file_path, sep=';', decimal=',')
        
        print(f"Loaded {len(df)} rows from Excel file")
        print(f"Columns found: {list(df.columns)}")
        
        return df
    
    except Exception as e:
        print(f"Error reading Excel file: {e}")
        return None

def process_coordinates(df, lat_col=None, lon_col=None, timestamp_col=None):
    """
    Process and clean coordinate data
    
    Args:
        df (pandas.DataFrame): Input DataFrame
        lat_col (str): Name of latitude column
        lon_col (str): Name of longitude column  
        timestamp_col (str): Name of timestamp column
    
    Returns:
        pandas.DataFrame: Processed DataFrame
    """
    # Auto-detect columns if not specified
    if not lat_col:
        lat_candidates = ['lat', 'latitude', 'y', 'lat_deg', 'latitude_deg']
        for col in df.columns:
            if any(candidate in col.lower() for candidate in lat_candidates):
                lat_col = col
                break
    
    if not lon_col:
        lon_candidates = ['lon', 'lng', 'longitude', 'x', 'lon_deg', 'longitude_deg']
        for col in df.columns:
            if any(candidate in col.lower() for candidate in lon_candidates):
                lon_col = col
                break
                
    if not timestamp_col:
        time_candidates = ['time', 'timestamp', 'date', 'datetime', 'created_at']
        for col in df.columns:
            if any(candidate in col.lower() for candidate in time_candidates):
                timestamp_col = col
                break
    
    if not lat_col or not lon_col:
        print("Available columns:", list(df.columns))
        raise ValueError("Could not auto-detect latitude/longitude columns. Please specify manually.")
    
    print(f"Using columns: Latitude='{lat_col}', Longitude='{lon_col}', Timestamp='{timestamp_col}'")
    
    # Create working DataFrame
    processed_df = df.copy()
    
    # Clean and convert coordinates - handle European decimal format (comma instead of period)
    def convert_coordinate(coord_series):
        """Convert coordinates from European format (comma) to US format (period)"""
        return coord_series.astype(str).str.replace(',', '.', regex=False)
    
    processed_df['lat'] = pd.to_numeric(convert_coordinate(processed_df[lat_col]), errors='coerce')
    processed_df['lon'] = pd.to_numeric(convert_coordinate(processed_df[lon_col]), errors='coerce')
    
    # Handle timestamp if present
    if timestamp_col and timestamp_col in df.columns:
        processed_df['timestamp'] = pd.to_datetime(processed_df[timestamp_col], errors='coerce')
        processed_df = processed_df.sort_values('timestamp')
    
    # Remove invalid coordinates
    initial_count = len(processed_df)
    processed_df = processed_df.dropna(subset=['lat', 'lon'])
    
    # Filter reasonable coordinate ranges
    processed_df = processed_df[
        (processed_df['lat'].between(-90, 90)) & 
        (processed_df['lon'].between(-180, 180))
    ]
    
    final_count = len(processed_df)
    if final_count < initial_count:
        print(f"Filtered out {initial_count - final_count} invalid coordinate entries")
    
    return processed_df

def create_map(df, output_file='map.html', map_style='OpenStreetMap'):
    """
    Create optimized interactive map with plotted coordinates and date/time filtering
    
    Args:
        df (pandas.DataFrame): DataFrame with lat, lon, and optional timestamp columns
        output_file (str): Output HTML file name
        map_style (str): Map tile style
    """
    if len(df) == 0:
        print("No valid coordinates to plot!")
        return
    
    # Calculate map center
    center_lat = df['lat'].mean()
    center_lon = df['lon'].mean()
    
    # Create base map
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=10,
        tiles=map_style,
        prefer_canvas=True  # Better performance for many markers
    )
    
    # Prepare data for JavaScript
    has_timestamps = 'timestamp' in df.columns and df['timestamp'].notna().any()
    
    # Optimize for large datasets - use clustering for performance
    if len(df) > 100:
        marker_cluster = plugins.MarkerCluster(
            max_cluster_radius=40,
            spiderfyOnMaxZoom=True,
            show_coverage_on_hover=False
        ).add_to(m)
    else:
        marker_cluster = m
    
    # Store compact marker data for filtering
    markers_data = []
    colors = ['red', 'blue', 'green', 'purple', 'orange']  # Reduced color palette for performance
    
    for idx, row in df.iterrows():
        # Create compact popup
        popup_text = f"#{idx}<br>{row['lat']:.4f}, {row['lon']:.4f}"
        
        # Prepare timestamp data
        timestamp_iso = ""
        if has_timestamps and pd.notna(row['timestamp']):
            timestamp_str = str(row['timestamp'])[:19]  # Truncate for performance
            timestamp_iso = row['timestamp'].isoformat()[:19] if hasattr(row['timestamp'], 'isoformat') else timestamp_str
            popup_text += f"<br>{timestamp_str}"
        
        # Simple marker for better performance
        marker = folium.CircleMarker(
            location=[row['lat'], row['lon']],
            radius=5,
            popup=popup_text,
            color=colors[idx % len(colors)],
            weight=2,
            opacity=0.8,
            fillOpacity=0.6
        )
        
        marker.add_to(marker_cluster)
        
        # Store compact marker data
        if has_timestamps:
            markers_data.append([
                float(row['lat']),
                float(row['lon']),
                timestamp_iso
            ])
        else:
            markers_data.append([
                float(row['lat']),
                float(row['lon'])
            ])
    
    # Add simplified path line if timestamp data is available
    if has_timestamps and len(df) > 1:
        # Sample path points for very large datasets to improve performance
        if len(df) > 500:
            step = len(df) // 200  # Max 200 points for path
            path_coords = df.iloc[::step][['lat', 'lon']].values.tolist()
        else:
            path_coords = df[['lat', 'lon']].values.tolist()
            
        folium.PolyLine(
            path_coords,
            color='red',
            weight=2,
            opacity=0.7
        ).add_to(m)
    
    # Simplified heatmap only for reasonable dataset sizes
    if 10 < len(df) <= 1000:
        heat_data = [[row['lat'], row['lon']] for idx, row in df.iterrows()]
        plugins.HeatMap(
            heat_data,
            max_zoom=18,
            radius=15,
            blur=10
        ).add_to(m)
    
    # Save the basic map first
    m.save(output_file)
    
    # Add optimized filtering controls if timestamps are available
    if has_timestamps:
        add_optimized_filtering_controls(output_file, markers_data, has_timestamps, df)
    
    print(f"Map saved as {output_file}")
    print(f"Plotted {len(df)} points")
    if has_timestamps:
        print("Optimized date/time filtering enabled!")
    
    return m

def add_optimized_filtering_controls(output_file, markers_data, has_timestamps, df):
    """Add lightweight HTML controls and optimized JavaScript for date/time filtering"""
    
    # Read the generated HTML file
    with open(output_file, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    # Find timestamps range for default values
    if has_timestamps:
        timestamps = df['timestamp'].dropna()
        min_date = timestamps.min().strftime('%Y-%m-%d')
        max_date = timestamps.max().strftime('%Y-%m-%d')
    else:
        min_date = max_date = ""
    
    # Lightweight CSS and HTML for the filter controls
    filter_controls = f"""
    <div id="filter-controls" style="position: absolute; top: 10px; right: 10px; background: white; padding: 10px; border-radius: 5px; box-shadow: 0 1px 5px rgba(0,0,0,0.2); z-index: 1000; font-family: Arial, sans-serif; font-size: 12px; width: 200px;">
        <div style="font-weight: bold; margin-bottom: 8px;">Filter Points</div>
        
        <div style="margin-bottom: 5px;">
            <input type="date" id="start-date" value="{min_date}" style="width: 100%; padding: 2px; font-size: 11px;">
        </div>
        
        <div style="margin-bottom: 5px;">
            <input type="date" id="end-date" value="{max_date}" style="width: 100%; padding: 2px; font-size: 11px;">
        </div>
        
        <div style="margin-bottom: 8px;">
            <button onclick="quickFilter()" style="width: 48%; padding: 4px; background: #4CAF50; color: white; border: none; border-radius: 2px; font-size: 11px; cursor: pointer;">Filter</button>
            <button onclick="resetFilter()" style="width: 48%; padding: 4px; background: #f44336; color: white; border: none; border-radius: 2px; font-size: 11px; cursor: pointer;">Reset</button>
        </div>
        
        <div id="filter-info" style="font-size: 10px; color: #666;">All {len(markers_data)} points</div>
    </div>
    """
    
    # Optimized JavaScript for filtering
    filter_script = f"""
    <script>
    const data = {str(markers_data)};
    let mapLayers = [];
    let pathLine = null;
    const mapObj = {output_file.replace('.html', '')}_map;
    
    // Optimized initialization
    setTimeout(() => {{
        mapObj.eachLayer(layer => {{
            if (layer instanceof L.CircleMarker) mapLayers.push(layer);
            if (layer instanceof L.Polyline) pathLine = layer;
        }});
    }}, 100);
    
    function quickFilter() {{
        const start = document.getElementById('start-date').value;
        const end = document.getElementById('end-date').value;
        if (!start || !end) return;
        
        const startTime = new Date(start + 'T00:00:00');
        const endTime = new Date(end + 'T23:59:59');
        let visible = 0;
        
        mapLayers.forEach((layer, i) => {{
            if (data[i] && data[i][2]) {{
                const time = new Date(data[i][2]);
                if (time >= startTime && time <= endTime) {{
                    mapObj.addLayer(layer);
                    visible++;
                }} else {{
                    mapObj.removeLayer(layer);
                }}
            }} else {{
                visible++;
            }}
        }});
        
        document.getElementById('filter-info').textContent = `${{visible}} of {len(markers_data)} points`;
    }}
    
    function resetFilter() {{
        mapLayers.forEach(layer => mapObj.addLayer(layer));
        document.getElementById('filter-info').textContent = 'All {len(markers_data)} points';
    }}
    </script>
    """
    
    # Insert controls and script efficiently
    body_pos = html_content.find('<body>') + 6
    html_content = html_content[:body_pos] + filter_controls + html_content[body_pos:]
    
    body_close = html_content.rfind('</body>')
    html_content = html_content[:body_close] + filter_script + html_content[body_close:]
    
    # Write optimized HTML
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)

def main():
    parser = argparse.ArgumentParser(description='Plot Excel coordinates on a map')
    parser.add_argument('file', help='Path to Excel file')
    parser.add_argument('--sheet', help='Sheet name (optional)')
    parser.add_argument('--lat-col', help='Latitude column name')
    parser.add_argument('--lon-col', help='Longitude column name') 
    parser.add_argument('--time-col', help='Timestamp column name')
    parser.add_argument('--output', default='map.html', help='Output HTML file name')
    parser.add_argument('--style', default='OpenStreetMap', 
                       choices=['OpenStreetMap', 'Stamen Terrain', 'Stamen Toner', 'CartoDB positron'],
                       help='Map style')
    
    args = parser.parse_args()
    
    # Check if file exists
    if not os.path.exists(args.file):
        print(f"Error: File '{args.file}' not found!")
        return
    
    # Read Excel data
    df = read_excel_data(args.file, args.sheet)
    if df is None:
        return
    
    # Process coordinates
    try:
        processed_df = process_coordinates(df, args.lat_col, args.lon_col, args.time_col)
    except ValueError as e:
        print(f"Error: {e}")
        return
    
    # Create map
    create_map(processed_df, args.output, args.style)
    print(f"Done! Open {args.output} in your browser to view the map.")

if __name__ == "__main__":
    main()