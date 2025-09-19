
#                        INTEGRATION OF RENEWABLES IN THE ELECTRIC GRID
#                                SYSTEM BALANCE FOR SWITZERLAND
#                                       COURSE PROJECT




import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import pyomo.environ as pyo
import warnings

# OPTIONS
pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
warnings.filterwarnings("ignore")

# INPUT VALUES for scaling

solar_cap = 10_000
wind_cap = 10_000
#rene_cap = 10_000 # refers to MW of installed solar capacity
#wind_cap = 10_000 #  refers to MW of installed wind capacity


### DEMAND DATA HANDLING

# Reading the data
#df_demand = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/energy_overview_switzerland_2019.csv', encoding='ISO-8859-1', on_bad_lines='skip', low_memory='false', header=1)
#df_pv = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/pv_1mw_simulated.csv', on_bad_lines='skip', low_memory='false', header=3)
#df_wind = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/wind_1mw_simulated.csv', on_bad_lines='skip', low_memory='false', header=3)

# Dataset correction for measured generation
rows_to_skip = [0,1,2,5,6,7]
for i in range(33, 9860, 27):
    rows_to_skip.extend([i-1, i, i+1]) # extend is like append, but with multiple objects

# Reading the data (Modifying access path)
df_demand = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/energy_overview_switzerland_2019.csv', encoding='ISO-8859-1', on_bad_lines='skip', low_memory='false')
df_pv = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/pv_1mw_simulated.csv', header=3)
df_wind = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/wind_1mw_simulated.csv', header=3)


df_generation_measured = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/Actual_generation_per_production_type_2019_full_year.csv', skiprows = rows_to_skip, header=1, usecols = range(0,23))

# Data cleaning, column renaming
df_demand = df_demand[[df_demand.columns[0], df_demand.columns[3]]].copy()
df_demand.columns = ['Time', 'Energy_Demand_kWh']
df_demand.loc[:, 'Energy_Demand_kWh'] = pd.to_numeric(df_demand['Energy_Demand_kWh'], errors='coerce')
df_demand = df_demand.dropna()

# Replacing n/e to NaN and removing full NaN columns
df_generation_measured.replace('n/e', np.nan, inplace=True)
df_generation_measured = df_generation_measured[['MTU','Hydro Pumped Storage','Hydro Run-of-river and poundage','Hydro Water Reservoir','Nuclear','Solar','Wind Onshore']].copy()

# Grouping 15 minute values to hourly values
df_demand_hourly = df_demand['Energy_Demand_kWh'].groupby(df_demand.index // 4).sum()
df_demand_hourly.reset_index(drop=True, inplace=True)

# Formatting datetime
df_demand['Time'] = pd.to_datetime(df_demand['Time'], errors='coerce')
timestamps_hourly = df_demand['Time'].iloc[::4].dt.floor('H').reset_index(drop=True)

# Assignment of time to energy demand and MWh column creation
df_demand_final = pd.DataFrame({'Time': timestamps_hourly,'Energy_Demand_kWh': df_demand_hourly})
df_demand_final['Energy_Demand_MWh'] = df_demand_final['Energy_Demand_kWh'] / 1_000
df_demand_final.set_index('Time', inplace = True)


# Plotting the energy demand
plt.figure(figsize=(12, 6))
plt.plot(df_demand_final['Energy_Demand_kWh'], label='Energy_Demand_kWh')
plt.xlabel('Time')
plt.ylabel('Energy_Demand_kWh')
plt.title('Hourly Energy demand in Switzerland (2019)')
plt.xticks(rotation=45)
plt.grid()
plt.legend()
plt.tight_layout()
plt.show()


### SOLAR DATA HANDLING

# Column renaming, copying the df, formatting datetime
df_pv.columns = ['Time', 'Local time', 'Energy_Production_kWh']
df_pv_final = df_pv[['Time', 'Energy_Production_kWh']].copy()
df_pv_final['Time'] = pd.to_datetime(df_pv_final['Time'], errors='coerce')

# Scaling the capacity and creating the MWh column
df_pv_final['Energy_Production_kWh'] = df_pv_final['Energy_Production_kWh'] * solar_cap #Scaling
df_pv_final['Energy_Production_MWh'] = df_pv_final['Energy_Production_kWh'] / 1_000
df_pv_final.set_index('Time', inplace = True)

# Plotting the Solar production
plt.figure(figsize=(12, 6))
plt.plot(df_pv_final['Energy_Production_MWh'], label='Solar Production [MWh]')
plt.xlabel('Time')
plt.ylabel('Solar Production (MWh)')
plt.title('Hourly Solar Energy Production in Switzerland')
plt.xticks(rotation=45)
plt.grid()
plt.legend()
plt.tight_layout()
plt.show()

### WIND DATA HANDLING

# Column renaming, copying the df, formatting datetime
df_wind.columns = ['Time', 'Local time', 'Energy_Production_kWh']
df_wind_final = df_wind[['Time', 'Energy_Production_kWh']].copy()
df_wind_final['Time'] = pd.to_datetime(df_wind_final['Time'], errors='coerce')

# Scaling the capacity and creating the MWh column
df_wind_final['Energy_Production_kWh'] = df_wind_final['Energy_Production_kWh'] * wind_cap #Scaling
df_wind_final['Energy_Production_MWh'] = df_wind_final['Energy_Production_kWh'] / 1_000
df_wind_final.set_index('Time', inplace = True)

# Plotting the Wind production
plt.figure(figsize=(12, 6))
plt.plot(df_wind_final['Energy_Production_MWh'], label='Wind Production [MWh]')
plt.xlabel('Time')
plt.ylabel('Wind Production (MWh)')
plt.title('Hourly Wind Energy Production in Switzerland')
plt.xticks(rotation=45)
plt.grid()
plt.legend()
plt.tight_layout()
plt.show()


### DATA ANALYTICS

# Summing up the total yearly demand
total_demand = sum(df_demand_final['Energy_Demand_kWh']) / 1_000_000
print('Total yearly demand: ',round(total_demand,2), 'TWh')

# Summing up the total yearly solar generation
total_solar_gen = sum(df_pv_final['Energy_Production_MWh']) / 1_000_000
print('Total yearly solar prod. :', round(total_solar_gen,2), 'TWh')

# Summing up the total yearly wind generation
total_wind_gen = sum(df_wind_final['Energy_Production_MWh']) / 1_000_000
print('Total yearly wind prod. :', round(total_wind_gen,2), 'TWh')


# Plotting the Demand + Wind + Solar PV in one graph
plt.figure(figsize=(12, 6))
plt.plot(df_demand_final['Energy_Demand_MWh'], label='Energy demand [MWh]')
plt.plot(df_pv_final['Energy_Production_MWh'], label='Solar Production [MWh]')
plt.plot(df_wind_final['Energy_Production_MWh'], label='Wind Production [MWh]')
plt.xlabel('Time')
plt.ylabel('Wind Production (MWh)')
plt.title('Hourly Demand + Wind + Solar PV in Switzerland')
plt.xticks(rotation=45)
plt.grid()
plt.legend()
plt.tight_layout()
plt.show()


### COMMON DATASET

# Creating the main dataframe, called "df", which includes the cleaned and formatted demand [MWh], solar + wind generation [MWh]
df = df_demand_final[['Energy_Demand_MWh']].copy()
df['Solar_Energy_Production_MWh'] = df_pv_final['Energy_Production_MWh'].copy()
df['Wind_Energy_Production_MWh'] = df_wind_final['Energy_Production_MWh'].copy()

# The following variable names are the column names in the df, can be copied to access the different columns with header-name-calling
# Time, Energy_Demand_kWh, Solar_Energy_Production_MWh, Wind_Energy_Production_MWh 

# Creating a new column which describes the Demand minus Renewables
df['System_balance_MWh'] = df['Energy_Demand_MWh'] - df['Solar_Energy_Production_MWh'] - df['Wind_Energy_Production_MWh']
negative_sum = df[df['System_balance_MWh'] < 0]['System_balance_MWh'].sum()
#print(round(negative_sum,2))

# Calculating and printing the curtailment (Demand - Generation) < 0 and storing it in a new pandas column
df['generation_curtailment'] = -1*(df[df['System_balance_MWh'] < 0]['System_balance_MWh'])
df['generation_curtailment'] = df['generation_curtailment'].replace(np.nan, 0).round(2)
generation_curtailment_TWh = (df['generation_curtailment'].sum() / 1_000_000).round(2)
#print('Total Energy curtailed: ', generation_curtailment_TWh, ' TWh')

# Calculating and printing the load not supplied (Demand - Generation) > 0 and storing it in a new pandas column
df.reset_index(inplace=True)
df['load_not_supplied'] = df[df['System_balance_MWh'] > 0]['System_balance_MWh']
df['load_not_supplied'] = df['load_not_supplied'].replace(np.nan, 0).round(2)
df.set_index('Time', inplace = True)
load_not_supplied_total_TWh = (df['load_not_supplied'].sum() / 1_000_000).round(2)
#print('Total Energy not supplied: ', load_not_supplied_total_TWh, ' TWh')

# Adding an additional column with the sum of wind + solar, then a plot to see graphically the difference with demand
df['Total_renewable_gen_MWh'] = df['Wind_Energy_Production_MWh'] + df['Solar_Energy_Production_MWh']
df = df.iloc[:, [0,1,2,6,3,4,5]]

# Deleting the last row since it doesn't contain data
df = df.drop(df.index[-1])

# Plotting the Demand + Sum of renewables generation
plt.figure(figsize=(12, 6))
plt.plot(df['Energy_Demand_MWh'], label='Switzerland Energy Demand [kWh]')
plt.plot(df['Total_renewable_gen_MWh'], label='Total Renewable Generation (Wind & Solar) [MWh]')
plt.xlabel('Time')
plt.ylabel('Power [MWh]')
plt.title('Comparison between renewables production & demand')
plt.xticks(rotation=45)
plt.grid()
plt.legend()
plt.tight_layout()
plt.show()

# Saving the main dataframe.
# df.to_excel('Switzerland_main_dataframe.xlsx', index = True)
# df.to_csv('Switzerland_main_dataframe.csv', encoding='utf-8', index=True)



# Calculating the maximum capacity to supply all the demand.
"""
# Defining the variables as input
demand = df['Energy_Demand_MWh']
wind_production = df['Wind_Energy_Production_MWh']
solar_production = df['Solar_Energy_Production_MWh']
System_balance_MWh = df['System_balance_MWh']

low_capacity = 2  # Lower bound for capacity
high_capacity = 3  # Upper bound for capacity
tolerance = 0.01  # Accepted tolerance

# Loop to evaluate within two boundaries and certain tolerance
# The convergence was set to 10 decimal points due to the loop was not converging with less
while high_capacity - low_capacity > 1e-10:  # Precision for convergence
    capacity = (low_capacity + high_capacity) / 2
    new_wind_production = wind_production * capacity
    new_solar_production = solar_production * capacity
    System_balance_MWh = demand - new_solar_production - new_wind_production

    if abs(System_balance_MWh.sum()) < tolerance:
        break
    elif System_balance_MWh.sum() > 0:
        low_capacity = capacity
    else:
        high_capacity = capacity

# Final dataframe updated with the new production and system balance
df['New_wind_production'] = new_wind_production
scaled_wind_gen = new_wind_production.sum()/1_000_000

df['New_solar_production'] = new_solar_production
scaled_solar_gen = new_solar_production.sum()/1_000_000

df['New_System_Balance'] = System_balance_MWh
new_system_balance = df['New_System_Balance'].sum()
system_optimal_capacity = capacity * rene_cap # This is the total capacity including the one assumed in the beggining.

"""

"""
# All important values grouped and stored in a dataframe
results = {
    'Metric': ['Total yearly demand [TWh]', 'Total yearly solar prod [TWh]', 'Total yearly wind prod [TWh]',
               'Total Energy curtailed [TWh]', 'Total Energy not supplied [TWh]', 'Scaled wind generation [TWh]',
               'Scaled solar generation [TWh]','optimal system capacity [GW]', 'New system balance [kW]'],
    'Value': [round(total_demand,2), round(total_solar_gen,2), round(total_wind_gen,2),
               generation_curtailment_TWh, load_not_supplied_total_TWh, round(scaled_wind_gen,2), 
               round(scaled_solar_gen,2), round(system_optimal_capacity/1000, 6), round(System_balance_MWh.sum()*1000,2)]
    }

results_df = pd.DataFrame(results)
"""

# Values to be shown in the screen
print('Total yearly demand: ',round(total_demand,2), 'TWh')
print('Total yearly solar prod. :', round(total_solar_gen,2), 'TWh')
print('Total yearly wind prod. :', round(total_wind_gen,2), 'TWh')
print('Total Energy curtailed: ', generation_curtailment_TWh, ' TWh')
print('Total Energy not supplied: ', load_not_supplied_total_TWh, ' TWh')
print(round(negative_sum,2))
#print(f'The scaled wind generation is: {scaled_wind_gen:.2f} MWh')
#print(f'The scaled solar generation is: {scaled_solar_gen:.2f} MWh')
#print(f'The optimal system capacity is: {system_optimal_capacity/1000:.6f} GW')
#print(f'The new system balance is: {System_balance_MWh.sum()*1000:.6f} kWh')

"""

# The dataframe we are working on is "df"
# The dataframe containing the important values is "results_df"




# Plotting the actual production

plt.figure(figsize=(12, 6))
plt.plot(df_generation_measured['New_wind_production'], label='Energy Demand [MWh]')
plt.plot(df_generation_measured['New_wind_production'], label='New Wind Production [MWh]')
plt.plot(df['New_solar_production'], label='New Solar Production [MWh]')
plt.plot(df['New_System_Balance'], label='New System Balance [MWh]')
plt.xlabel('Time')
plt.ylabel('Power [MWh]')
plt.title('Updated Demand, New Wind and Solar Production, and System Balance')
plt.xticks(rotation=45)
plt.grid()
plt.legend()
plt.tight_layout()
plt.show()


"""

# 'MTU','Hydro Pumped Storage','Hydro Run-of-river and poundage','Hydro Water Reservoir','Nuclear','Solar','Wind Onshore'
df = df.join(df_generation_measured.set_index(df.index)).copy()
df["Generation w/o renewables"] = df["Hydro Pumped Storage"] + df["Hydro Run-of-river and poundage"] + df["Hydro Water Reservoir"]# + df["Nuclear"]

df['new2_System_balance_MWh'] = df['Energy_Demand_MWh'] - df['Solar_Energy_Production_MWh'] - df['Wind_Energy_Production_MWh'] - df["Hydro Pumped Storage"] - df["Hydro Run-of-river and poundage"] - df["Hydro Water Reservoir"]# - df["Nuclear"]
new2_negative_sum = df[df['new2_System_balance_MWh'] < 0]['new2_System_balance_MWh'].sum()
#print(round(negative_sum,2))


# Calculating and printing the new curtailment (Demand - Generation) < 0 and storing it in a new pandas column
df['new2_generation_curtailment'] = -1*(df[df['new2_System_balance_MWh'] < 0]['new2_System_balance_MWh'])
df['new2_generation_curtailment'] = df['new2_generation_curtailment'].replace(np.nan, 0).round(2)
new2_generation_curtailment_TWh = (df['new2_generation_curtailment'].sum() / 1_000_000).round(2)

# Calculating and printing the load not supplied (Demand - Generation) > 0 and storing it in a new pandas column
df.reset_index(inplace=True)
df['new2_load_not_supplied'] = df[df['new2_System_balance_MWh'] > 0]['new2_System_balance_MWh']
df['new2_load_not_supplied'] = df['new2_load_not_supplied'].replace(np.nan, 0).round(2)
new2_load_not_supplied_total_TWh = (df['new2_load_not_supplied'].sum() / 1_000_000).round(2)

# Adding an additional column with the sum of wind + solar, then a plot to see graphically the difference with demand
df['new2_Total_renewable_gen_MWh'] = df['Wind_Energy_Production_MWh'] + df['Solar_Energy_Production_MWh'] + df["Hydro Pumped Storage"] + df["Hydro Run-of-river and poundage"] + df["Hydro Water Reservoir"]# + df["Nuclear"]




# Values to be shown in the screen

print('New2 Total Energy curtailed: ', new2_generation_curtailment_TWh, ' TWh')
print('New2 Total Energy not supplied: ', new2_load_not_supplied_total_TWh, ' TWh')




"""
# Define the Pyomo model
model = pyo.ConcreteModel()

# Time index set for the hours (using integer indexing for simplicity)
model.hour = pyo.Set(initialize=range(len(df)))  # Use range-based index for hours

# Variables for generation capacities
model.nuclear_capacity = pyo.Var(within=pyo.NonNegativeReals, initialize=1000)  # Nuclear capacity in MW
model.gas_capacity = pyo.Var(within=pyo.NonNegativeReals, initialize=1000)      # Gas capacity in MW
model.solar_capacity = pyo.Var(within=pyo.NonNegativeReals, initialize=1000)    # Solar capacity in MW
model.wind_capacity = pyo.Var(within=pyo.NonNegativeReals, initialize=1000)     # Wind capacity in MW

# Hourly power outputs for each technology
model.nuclear_output = pyo.Var(model.hour, within=pyo.NonNegativeReals)
model.gas_output = pyo.Var(model.hour, within=pyo.NonNegativeReals)



# Costs (Example)
CAPEX_nuclear = 3600  # €/kW
CAPEX_gas = 823  # €/kW
CAPEX_solar = 800  # €/kW
CAPEX_wind = 1200  # €/kW

OPEX_nuclear = 0.02  # €/kWh
OPEX_gas = 0.15  # €/kWh
OPEX_solar = 0.01  # €/kWh
OPEX_wind = 0.015  # €/kWh


# Installed capacities (decision variables)
model.solar_capacity = pyo.Var(within=pyo.NonNegativeReals, initialize=1000)  # Solar capacity in MW
model.wind_capacity = pyo.Var(within=pyo.NonNegativeReals, initialize=1000)   # Wind capacity in MW

# Solar and Wind hourly generation profiles (scaled by capacity)
def solar_generation_rule(m, t):
    # Access the t-th row of the DataFrame using iloc (integer location)
    return df.iloc[t]['Solar_Energy_Production_MWh'] * m.solar_capacity / solar_cap  # Scale by installed capacity

def wind_generation_rule(m, t):
    return df.iloc[t]['Wind_Energy_Production_MWh'] * m.wind_capacity / wind_cap  # Scale by installed capacity



model.solar_output = pyo.Expression(model.hour, rule=solar_generation_rule)
model.wind_output = pyo.Expression(model.hour, rule=wind_generation_rule)



# Power balance constraint to ensure generation meets demand
def balance_constraint(m, t):
    total_generation = (m.nuclear_output[t] +
                        m.gas_output[t] +
                        m.solar_output[t] +  # Scaled solar generation
                        m.wind_output[t])     # Scaled wind generation
    
    return total_generation >= df.iloc[t]['Energy_Demand_MWh']

model.balance_constraint = pyo.Constraint(model.hour, rule=balance_constraint)


# Objective function to minimize total cost (CAPEX + OPEX)
def objective_function(m):
    total_CAPEX = (m.nuclear_capacity * CAPEX_nuclear +
                   m.gas_capacity * CAPEX_gas +
                   m.solar_capacity * CAPEX_solar +
                   m.wind_capacity * CAPEX_wind)
    
    total_OPEX = sum(
        m.nuclear_output[t] * OPEX_nuclear +
        m.gas_output[t] * OPEX_gas +
        m.solar_output[t] * OPEX_solar +
        m.wind_output[t] * OPEX_wind
        for t in m.hour
    )
    
    return total_CAPEX + 50 * total_OPEX  # Assuming 50-year time period

model.objective = pyo.Objective(rule=objective_function, sense=pyo.minimize)

opt = pyo.SolverFactory('glpk')
results = opt.solve(model)

# Extract results
nuclear_capacity_opt = pyo.value(model.nuclear_capacity)
gas_capacity_opt = pyo.value(model.gas_capacity)
solar_capacity_opt = pyo.value(model.solar_capacity)
wind_capacity_opt = pyo.value(model.wind_capacity)

# Create new columns in the DataFrame for optimized hourly outputs
df['Nuclear_Generation_MWh'] = [pyo.value(model.nuclear_output[t]) for t in model.hour]
df['Gas_Generation_MWh'] = [pyo.value(model.gas_output[t]) for t in model.hour]
df['Solar_Generation_MWh'] = [pyo.value(model.solar_output[t]) for t in model.hour]
df['Wind_Generation_MWh'] = [pyo.value(model.wind_output[t]) for t in model.hour]

# Add the optimized installed capacities to the DataFrame (broadcasted to all rows as they are constants)
df['Nuclear_Capacity_MW'] = nuclear_capacity_opt
df['Gas_Capacity_MW'] = gas_capacity_opt
df['Solar_Capacity_MW'] = solar_capacity_opt
df['Wind_Capacity_MW'] = wind_capacity_opt

# Show the updated DataFrame
print(df.head())  # Print the first few rows of the DataFrame to check the results

# Optionally save the updated DataFrame to a CSV file
# df.to_csv('optimized_generation_results.csv', index=False)


"""




# Define the time steps (24 hours)
l_t = list(df['Time'])  # Use 'Hour' column from DataFrame

# Define the Pyomo model
model = pyo.ConcreteModel()

# Define the time index set for the hours in your DataFrame
model.hour = pyo.Set(initialize=l_t)

# Define decision variables:
# Pnuc: Nuclear power (constant throughout the day, in MW)
initialized_nuc_cap = 0
model.Pnuc = pyo.Var(initialize=initialized_nuc_cap, within=pyo.NonNegativeReals)

# Ppgas: Maximum gas power plant capacity (constant, in MW)
model.Ppgas = pyo.Var(initialize=4000, within=pyo.NonNegativeReals)  # Example fixed capacity

# Pgas_t: Hourly gas power output (decision variable for each hour t)
model.Pgas_t = pyo.Var(model.hour, within=pyo.NonNegativeReals)

# 3. Constraints
# Define Pyomo parameters for demand and renewable generation for each hour
model.energy_demand = pyo.Param(model.hour, initialize=lambda m, t: df.loc[df['Time'] == t, 'Energy_Demand_MWh'].values[0])
model.solar_generation = pyo.Param(model.hour, initialize=lambda m, t: df.loc[df['Time'] == t, 'Solar_Energy_Production_MWh'].values[0])
model.wind_generation = pyo.Param(model.hour, initialize=lambda m, t: df.loc[df['Time'] == t, 'Wind_Energy_Production_MWh'].values[0])
model.hydro_storage = pyo.Param(model.hour, initialize=lambda m, t: df.loc[df['Time'] == t, 'Hydro Pumped Storage'].values[0])
model.hydro_run_of_river = pyo.Param(model.hour, initialize=lambda m, t: df.loc[df['Time'] == t, 'Hydro Run-of-river and poundage'].values[0])
model.hydro_reservoir = pyo.Param(model.hour, initialize=lambda m, t: df.loc[df['Time'] == t, 'Hydro Water Reservoir'].values[0])
model.nuclear_generation = pyo.Param(initialize=lambda m: m.Pnuc, within=pyo.Any)

# Power balance constraint: Ensure total generation >= load demand at each hour
def Constraint_balance(m, t):
    # Calculate total generation at time t
    total_generation = (
        m.nuclear_generation +
        m.Pgas_t[t] +
        m.solar_generation[t] +
        m.wind_generation[t] +
        m.hydro_storage[t] +
        m.hydro_run_of_river[t] +
        m.hydro_reservoir[t]
    )

    # Ensure total generation meets or exceeds demand
    return total_generation >= m.energy_demand[t]

# Add the power balance constraint to the model
model.Constr_balance = pyo.Constraint(model.hour, rule=Constraint_balance)

# Gas power plant sizing constraint: Ensure hourly gas output doesn't exceed the plant's maximum capacity
def Constraint_gas_size(m, t):
    return m.Pgas_t[t] <= m.Ppgas

# Add the gas power plant size constraint to the model
model.Constr_gas_size = pyo.Constraint(model.hour, rule=Constraint_gas_size)

# 4. Objective function: Minimize total costs (CAPEX + OPEX) over 50 years
def func_obj(m):
    CAPEX_nuc = m.Pnuc * 3600 * 10**3  # 3600 €/kW
    OPEX_nuc = m.Pnuc * 0.02 * 10**3 * 8760  # 0.02 €/kWh * 8760 hours/year
    CAPEX_gas = m.Ppgas * 823 * 10**3  # 823 €/kW
    OPEX_gas = sum(m.Pgas_t[t] * 1 for t in l_t) * 365 * 0.15 * 10**3  # 0.15 €/kWh
    return CAPEX_nuc + OPEX_nuc * 50 + CAPEX_gas + OPEX_gas * 50

# Set the objective function in the model
model.goal = pyo.Objective(rule=func_obj, sense=pyo.minimize)

# 5. Solve the model
opt = pyo.SolverFactory('glpk')
results = opt.solve(model)

dict1 = model.Pgas_t.get_values()
gas_outputs = model.Pgas_t.get_values()
gas_series = pd.Series(gas_outputs)
df["Gas generation opt in MWh"] = gas_series.values
df['Nuclear Generation opt in MWh'] = initialized_nuc_cap
df["load not supplied after opt"] = df['new2_load_not_supplied'] - df["Gas generation opt in MWh"] - df['Nuclear Generation opt in MWh']

# Values to be shown in the screen


new3_load_not_supplied_total_TWh = df["load not supplied after opt"].sum()
print('New3 Total Energy not supplied: ', new3_load_not_supplied_total_TWh, ' TWh')



df.loc['1':'24'].plot(title = 'One day dataset')

df['system_balance_opt'] = df['Energy_Demand_MWh'] - df['Hydro Pumped Storage'] - df['Hydro Run-of-river and poundage'] - df['Hydro Water Reservoir'] - df['Solar_Energy_Production_MWh'] - df['Wind Onshore'] - df["Wind_Energy_Production_MWh"] - df["Gas generation opt in MWh"] - df['Nuclear Generation opt in MWh']
df['generation_curtailment_opt'] = -1*(df[df['system_balance_opt'] < 0]['system_balance_opt'])

left_columns = ['Time',
 'Energy_Demand_MWh',
 'Solar_Energy_Production_MWh',
 'Wind_Energy_Production_MWh',
 'Total_renewable_gen_MWh',
 'System_balance_MWh',
 'generation_curtailment',
 'load_not_supplied',
 'New_wind_production',
 'New_solar_production',
 'New_System_Balance',
 'MTU',
 'Generation w/o renewables',
 'new2_System_balance_MWh',
 'new2_generation_curtailment',
 'new2_load_not_supplied',
 'new2_Total_renewable_gen_MWh',
 'Gas generation opt in MWh',
 'Nuclear Generation opt in MWh',
 'load not supplied after opt']

demand_columns = ['Energy_Demand_MWh']

generation_columns = [ 'Solar_Energy_Production_MWh',
 'Wind_Energy_Production_MWh']

actual_generation_columns = ['Hydro Pumped Storage',
 'Hydro Run-of-river and poundage',
 'Hydro Water Reservoir',
 'Nuclear',
 'Solar',
 'Wind Onshore']

calculation_columns = ['System_balance_MWh',
 'generation_curtailment',
 'load_not_supplied']

new2_calculations = ['new2_System_balance_MWh',
 'new2_generation_curtailment',
 'new2_load_not_supplied',
 'new2_Total_renewable_gen_MWh']

optimization_columns = ['Energy_Demand_MWh', 'new2_Total_renewable_gen_MWh', 'Gas generation opt in MWh',
 'Nuclear Generation opt in MWh',
 #'load not supplied after opt',
 'system_balance_opt' ,
 'generation_curtailment_opt']


df.iloc[:48, :][demand_columns].plot(title='Actual demand', figsize=(12, 6))
plt.xlabel('Time')
plt.ylabel('Energy_Demand_MWh')
plt.show()

df.iloc[:48, :][generation_columns].plot(title='Synthetic generation', figsize=(12, 6))
plt.xlabel('Time')
plt.ylabel('Synthetic_Energy_Generation_MWh')
plt.show()

df.iloc[:48, :][actual_generation_columns].plot(title='Actual generation', figsize=(12, 6))
plt.xlabel('Time')
plt.ylabel('Actual_Energy_Generation_MWh')
plt.show()

#df.iloc[:48, :][calculation_columns].plot(title='Calculations', figsize=(12, 6))
#plt.xlabel('Time')
#plt.ylabel('Calculated_Variables_MWh')
#plt.show()

df.iloc[:48, :][new2_calculations].plot(title='New2 Calculations', figsize=(12, 6))
plt.xlabel('Time')
plt.ylabel('Energy in MWh')
plt.legend(['System Balance','Total Curtailment','Load not supplied', 'Total renewable generation'], loc='upper left')
plt.show()

df.iloc[:48, :][optimization_columns].plot(title='Optimization', figsize=(12, 6))
plt.xlabel('Time')
plt.ylabel('Energy in MWh')
plt.legend(['Total Demand',
            'Total Renewable Generation',
            'Gas generation (optimized)',
 'Nuclear Generation (optimized)',
 'System Balance' ,
 'System Curtailment'], loc='upper left')
plt.show()
