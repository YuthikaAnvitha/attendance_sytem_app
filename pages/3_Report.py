from home import st
from home import face_rec
import pandas as pd

st.set_page_config(page_title='Reporting', layout='wide')
st.subheader('Reporting')

# Retrieve logs data and show in report.py
# Extract data from Redis list

name = 'attendance:logs'
def load_logs(name, end=-1):
    logs_list = face_rec.r.lrange(name, start=0, end=end)
    return logs_list

tab1, tab2, tab3 = st.tabs(['Registered Data', 'Logs', 'Attendance Report'])

with tab1:
    if st.button('Refresh Data'):
        with st.spinner('Retrieving Data from Redis db...'):
            redis_face_db = face_rec.retrieve_data(name='academy:register')
            st.dataframe(redis_face_db[['Name', 'Role']])
            
with tab2:
    if st.button('Refresh Logs'):
        st.write(load_logs(name=name))
            
with tab3:
    st.subheader('Attendance Report')

    # Load logs into attribute logs_list
    logs_list = load_logs(name=name)

    # Step 1: Convert the logs that in list of bytes into list of string
    convert_byte_to_string = lambda x: x.decode('utf-8')
    logs_list_string = list(map(convert_byte_to_string, logs_list))

    # Step 2: Split string by @ and create nested list
    split_string = lambda x: x.split('@')
    logs_nested_list = list(map(split_string, logs_list_string))
    # Convert nested list info into dataframe

    logs_df = pd.DataFrame(logs_nested_list, columns=['Name', 'Role', 'Timestamp'])
    
    # Step 3: Time based Analysis or Report
    # Handling potential inconsistencies in timestamp formats
    logs_df['Timestamp'] = logs_df['Timestamp'].apply(lambda x: x.split('.')[0])
    logs_df['Timestamp'] = pd.to_datetime(logs_df['Timestamp'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
    logs_df['Date'] = logs_df['Timestamp'].dt.date

    # Step 3.1: Calculate In-time and Out-time
    # In time: At which person is first detected in that day (min Timestamp of the date)
    # Out time: At which person is last detected in that day (Max Timestamp of the date)
    report_df = logs_df.groupby(by=['Date', 'Name', 'Role']).agg(
        In_time=pd.NamedAgg(column='Timestamp', aggfunc='min'), # in time 
        Out_time=pd.NamedAgg(column='Timestamp', aggfunc='max') # out time
    ).reset_index()

    report_df['In_time'] = pd.to_datetime(report_df['In_time'])
    report_df['Out_time'] = pd.to_datetime(report_df['Out_time'])

    report_df['Duration'] = report_df['Out_time'] - report_df['In_time']

    #STOP TILL THIS
    # Step 4: Marking Person is Present or Absent
    all_dates = report_df['Date'].unique()
    name_role = report_df[['Name','Role']].drop_duplicates().values.tolist()

    date_name_rol_zip = []
    for dt in all_dates:
        for name, role in name_role:
            date_name_rol_zip.append([dt, name, role])

    date_name_rol_zip_df = pd.DataFrame(date_name_rol_zip, columns=['Date','Name','Role'])
    # left join with report_df

    date_name_rol_zip_df = pd.merge(date_name_rol_zip_df, report_df, how='left',on=['Date','Name','Role'])

    # Duration
    # Hours
    date_name_rol_zip_df['Duration_seconds'] = date_name_rol_zip_df['Duration'].dt.seconds
    date_name_rol_zip_df['Duration_hours'] = date_name_rol_zip_df['Duration_seconds'] / (60*60)

    #st.write(date_name_rol_zip_df)
    def status_marker(x):
    
        if pd.Series(x).isnull().all():
            return 'Absent'
        
        elif x >= 0 and x < 1:
            return 'Absent (Less than 1 hr)'
        
        elif x >= 1 and x < 4:
            return 'Half Day (less than 4 hours)'

        elif x >= 4 and x < 6:
            return 'Half Day'

        elif x >= 6:
            return 'Present' 
        
    date_name_rol_zip_df['Status'] = date_name_rol_zip_df['Duration_hours'].apply(status_marker)
    
    st.dataframe(date_name_rol_zip_df)
