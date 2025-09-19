# -*- coding: utf-8 -*-
"""
Created on Tue Nov  5 22:28:21 2024

@author: kinim
"""

import pyomo.environ as pyo
import pandas as pd
import warnings
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

warnings.filterwarnings('ignore')
pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)

# Load data
# Reading the data (Modifying access path)
df_demand = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/energy_overview_switzerland_2019.csv', encoding='ISO-8859-1', on_bad_lines='skip', low_memory='false')
df_pv = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/pv_1mw_simulated.csv', header=3)
#df_wind = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/wind_1mw_simulated.csv', header=3)
df_wind = pd.read_csv('C:/Users/kinim/Documents/UPC/integration_renewables/Assignment_1/wind_1mw_simulated_wronglocation.csv', header=3)

# Data cleaning, column renaming
df_demand = df_demand[[df_demand.columns[0], df_demand.columns[3]]].copy()
df_demand.columns = ['Time', 'Energy_Demand_kWh']
df_demand.loc[:, 'Energy_Demand_kWh'] = pd.to_numeric(df_demand['Energy_Demand_kWh'], errors='coerce')
df_demand = df_demand.dropna()


df_demand_hourly = df_demand['Energy_Demand_kWh'].groupby(df_demand.index // 4).sum()
df_demand_hourly.reset_index(drop=True, inplace=True)

# Formatting datetime
df_demand['Time'] = pd.to_datetime(df_demand['Time'], errors='coerce')
timestamps_hourly = df_demand['Time'].iloc[::4].dt.floor('H').reset_index(drop=True)

# Assignment of time to energy demand and MWh column creation
df_demand_final = pd.DataFrame({'Time': timestamps_hourly,'Energy_Demand_kWh': df_demand_hourly})
df_demand_final['Demand [MWh]'] = df_demand_final['Energy_Demand_kWh'] / 1_000
df_demand_final.set_index('Time', inplace = True)


### SOLAR DATA HANDLING

# Column renaming, copying the df, formatting datetime
df_pv.columns = ['Time', 'Local time', 'Energy_Production_kWh']
df_pv_final = df_pv[['Time', 'Energy_Production_kWh']].copy()
df_pv_final['Time'] = pd.to_datetime(df_pv_final['Time'], errors='coerce')

# Scaling the capacity and creating the MWh column
df_pv_final['Solar unscaled [MWh]'] = df_pv_final['Energy_Production_kWh'] / 1_000
df_pv_final.set_index('Time', inplace = True)


# Column renaming, copying the df, formatting datetime
df_wind.columns = ['Time', 'Local time', 'Energy_Production_kWh']
df_wind_final = df_wind[['Time', 'Energy_Production_kWh']].copy()
df_wind_final['Time'] = pd.to_datetime(df_wind_final['Time'], errors='coerce')

# Scaling the capacity and creating the MWh column
df_wind_final['Wind unscaled [MWh]'] = df_wind_final['Energy_Production_kWh'] / 1_000
df_wind_final.set_index('Time', inplace = True)


# Optimization dataset:
df = df_demand_final[['Demand [MWh]']].copy()
df['Solar unscaled [MWh]'] = df_pv_final['Solar unscaled [MWh]'].copy()
df['Wind unscaled [MWh]'] = df_wind_final['Wind unscaled [MWh]'].copy()

# Deleting the last row since it doesn't contain data
df = df.drop(df.index[-1])




### Error-Checking and Analysis
"""

#cols = ['Demand [MWh]', 'Solar unscaled [MWh]', 'Wind unscaled [MWh]', 'Nuclear [MW]', 'Gas [MW]', 'Solar [MW]', 'Wind [MW]']
gen_cols = ['Solar unscaled [MWh]', 'Wind unscaled [MWh]']
dem_cols = ['Demand [MWh]']

df.iloc[:240, :][gen_cols].plot(title='Energy Demand', figsize=(12, 6))
plt.xlabel(df.index)
plt.ylabel('Energy Demand [MWh]')
plt.show()

df.iloc[:240, :][dem_cols].plot(title='Unscaled wind and solar generation', figsize=(12, 6))
plt.xlabel(df.index)
plt.ylabel('Energy Generation [MWh]')
plt.show()
"""


# Pre-calculate total demand and total unscaled renewable generation
total_demand = sum(df['Demand [MWh]'])
total_unscaled_renewables = sum(df['Solar unscaled [MWh]']) + sum(df['Wind unscaled [MWh]'])

# Initialize the optimization model
model = pyo.ConcreteModel()

# Define the time set based on the DataFrame index
model.t = pyo.Set(initialize=df.index)

# Now the other model components can use the set 'model.t' without encountering the error.

# Define parameters for demand
model.demand = pyo.Param(model.t, initialize=df['Demand [MWh]'].to_dict())
model.solar_profile = pyo.Param(model.t, initialize=df['Solar unscaled [MWh]'].to_dict())
model.wind_profile = pyo.Param(model.t, initialize=df['Wind unscaled [MWh]'].to_dict())


lifetime_analyzed = 25 # Analyzed time
lifetime_solar = 25
lifetime_wind = 25
lifetime_nuclear = 40
lifetime_gas = 30


minimum_share_renewables = 0.0 # 0.1 => 10 %


# Define decision variables
model.Pnuc = pyo.Var(within=pyo.NonNegativeReals)  # Nuclear bounded by max 7500 MW
#model.Pnuc = pyo.Var(within=pyo.NonNegativeReals, bounds = (0, 7500))  # Nuclear bounded by max 7500 MW

# Maximum Gas capacity for CAPEX
model.Ppgas = pyo.Var(within=pyo.NonNegativeReals)

# Variable gas power output for each time period (to adjust for remaining demand)
model.Pgas = pyo.Var(model.t, within=pyo.NonNegativeReals)

# Scaling factor for wind capacity (determines how much wind is installed based on profile)
model.wind_scale = pyo.Var(within=pyo.NonNegativeReals)

# Scaling factor for solar capacity (determines how much solar is installed based on profile)
model.solar_scale = pyo.Var(within=pyo.NonNegativeReals)


#CAPACITIES MW
model.charge_capacity = pyo.Param(initialize=2000) # MW
model.discharge_capacity = pyo.Param(initialize=2000) # MW

# QUANTITIES MWh
model.charge = pyo.Var(model.t, within=pyo.NonNegativeReals) # MWh
model.discharge = pyo.Var(model.t, within=pyo.NonNegativeReals) # MWh
model.soc = pyo.Var(model.t, within=pyo.NonNegativeReals)
model.curtailment = pyo.Var(model.t, within=pyo.NonNegativeReals) # MWh
model.storage_capacity = pyo.Param(initialize=10000)
model.initial_soc = pyo.Param(initialize=1500)


# EFFICIENCIES 0.X
model.charge_efficiency = pyo.Param(initialize=0.9)  # Efficiency for charging
model.discharge_efficiency = pyo.Param(initialize=0.9)  # Efficiency for discharging


model.total_demand = pyo.Expression(expr=sum(model.demand[t] for t in model.t))
model.total_unscaled_renewables = pyo.Expression(expr=sum(model.solar_profile[t] + model.wind_profile[t] for t in model.t))


def Constraint_balance(m, t):
    # Effective solar and wind generation is the scaled profile for each hour
    wind_generation = m.wind_scale * m.wind_profile[t]
    solar_generation = m.solar_scale * m.solar_profile[t]
    return (m.Pnuc + m.Pgas[t] + solar_generation + wind_generation) >= m.demand[t]
model.Constr_balance = pyo.Constraint(model.t, rule=Constraint_balance)



def Constraint_gas_capacity(m, t):
    return m.Pgas[t] <= m.Ppgas
model.Constr_gas_size = pyo.Constraint(model.t, rule=Constraint_gas_capacity)


def Constraint_min_share_renewables(m):
    renewables_total = m.wind_scale * sum(m.wind_profile[t] for t in m.t) + m.solar_scale * sum(m.solar_profile[t] for t in m.t)
    return renewables_total >= minimum_share_renewables * m.total_demand
model.Constr_min_share_renewables = pyo.Constraint(rule=Constraint_min_share_renewables)



def Constraint_define_curtailment_nonneg(m, t):
    renewable_excess = (
        m.wind_scale * m.wind_profile[t]
        + m.solar_scale * m.solar_profile[t]
        + m.Pnuc
        + m.Pgas[t]
        - m.demand[t]
    )
    return m.curtailment[t] >= renewable_excess
model.Constraint_define_curtailment = pyo.Constraint(model.t, rule=Constraint_define_curtailment_nonneg)



# def Constraint_curtailment_positive(m, t):
#     return m.curtailment[t] >= 0
# model.Constr_define_curtailment_positive = pyo.Constraint(model.t, rule=Constraint_curtailment_positive)

def Constraint_discharge_soc(m, t):
    return m.discharge[t] <= m.soc[t]
model.Constr_discharge_soc = pyo.Constraint(model.t, rule=Constraint_discharge_soc)

def Constraint_soc_capacity(m, t):
    return m.soc[t] <= m.storage_capacity
model.Constr_soc_capacity = pyo.Constraint(model.t, rule=Constraint_soc_capacity)

def Constraint_charge_limit(m, t):
    return m.charge[t] <= m.charge_capacity
model.Constr_charge_limit = pyo.Constraint(model.t, rule=Constraint_charge_limit)

def Constraint_discharge_limit(m, t):
    return m.discharge[t] <= m.discharge_capacity
model.Constr_discharge_limit = pyo.Constraint(model.t, rule=Constraint_discharge_limit)


def initial_SOC_constraint(m):
    t0 = next(iter(m.t))  # Get the first timestamp
    return m.soc[t0] == m.initial_soc

model.initial_SOC_constraint = pyo.Constraint(rule=initial_SOC_constraint)

# Define the SOC update constraint
def SOC_update(m, t):
    # Find the previous time step
    t_prev = next((tp for tp in reversed(list(m.t)) if tp < t), None)
    if t_prev is None:
        # Skip if there's no previous time step
        return pyo.Constraint.Skip
    return m.soc[t] == m.soc[t_prev] + m.charge[t_prev] * m.charge_efficiency - m.discharge[t_prev] * m.discharge_efficiency
model.SOC_update = pyo.Constraint(model.t, rule=SOC_update)






def func_obj(m):
    # Nuclear costs
    CAPEX_nuc = m.Pnuc * 10000 * 10**3  #EUR/MW of installed capacity
    OPEX_nuc = 8000 * 21.23 #EUR/MW/year

    # Gas plant costs
    CAPEX_gas = m.Ppgas * 588.6 * 10**3  #EUR/MW of installed capacity
    OPEX_gas = sum(m.Pgas[t] * 56.33 for t in m.t)  # 30€/MWh for variable OPEX (fuel cost)

    # Solar plant costs
    CAPEX_solar = m.solar_scale * 659.7 * 10**3  #EUR/MW of installed capacity
    OPEX_solar = 1000 * 30.55 #EUR/MW/year

    # Wind plant costs
    CAPEX_wind = m.wind_scale * 1373.4 * 10**3  #EUR/MW of installed capacity
    OPEX_wind = 2000 * 50.47 #EUR/MW/year
    
    # Penalty for curtailment (e.g., curtailment cost in EUR per MWh)
    CURTAILMENT_COST = 46  # Arbitrary cost for curtailment
    OPEX_curtailment = sum(m.curtailment[t] * CURTAILMENT_COST for t in m.t)
    
    Reward_Storage = 10 * sum(m.discharge[t] for t in m.t)

    # Total cost minimized (yearly cost basis over lifetime)
    return ((CAPEX_nuc * (lifetime_nuclear / lifetime_analyzed) + OPEX_nuc * lifetime_analyzed) +
            (CAPEX_gas * (lifetime_gas / lifetime_analyzed) + OPEX_gas * lifetime_analyzed) +
            (CAPEX_solar + OPEX_solar * lifetime_analyzed) +
            (CAPEX_wind + OPEX_wind * lifetime_analyzed) +
            OPEX_curtailment)
model.goal = pyo.Objective(rule=func_obj, sense=pyo.minimize)



# Step 6: Solve the model
opt = pyo.SolverFactory('glpk')
results = opt.solve(model, tee=True)
if results.solver.termination_condition == pyo.TerminationCondition.optimal:
    print("Optimal solution found!")


# Extract the optimized nuclear power capacity and solar / wind scaling factor
optimal_nuclear_capacity = model.Pnuc.value
optimal_solar_scale = model.solar_scale.value
optimal_wind_scale = model.wind_scale.value
optimal_gas_capacity = model.Ppgas.value
print("Debug: optimal_nuclear_capacity =", optimal_nuclear_capacity)
print("Optimized Nuclear Power Plant Capacity:", round(optimal_nuclear_capacity,1))
print("Optimized Solar Scale:", round(optimal_solar_scale,1))
print("Optimized Wind Scale:", round(optimal_wind_scale,1))
print("Optimized Gas Power Plant Capacity Scale:", round(optimal_gas_capacity,1))

# Extract gas power outputs for each hour and add them to the DataFrame
gas_output = {t: model.Pgas[t].value for t in model.t}
df['Nuclear [MWh]'] = optimal_nuclear_capacity  # Constant nuclear energy for all hours
df['Gas [MWh]'] = df.index.map(gas_output)  # Hourly gas power

# Calculate the effective solar and wind generation (based on the optimal solar scale)
df['Solar [MWh]'] = df['Solar unscaled [MWh]'] * optimal_solar_scale  # Scaled solar generation
df['Wind [MWh]'] = df['Wind unscaled [MWh]'] * optimal_wind_scale  # Scaled wind generation

# Add the energy balance to the data frame
df['Energy Balance [MWh]'] = df['Demand [MWh]'] - df['Nuclear [MWh]'] - df['Gas [MWh]'] - df['Solar [MWh]'] - df['Wind [MWh]']

# Extract the curtailment values for each time step and store them in a list
curtailment_values = [pyo.value(model.curtailment[t]) for t in model.t]

# Add the curtailment values to the DataFrame (assuming the time periods in 'df' match model.t)
df['Curtailment [MWh]'] = curtailment_values

# Add charge, discharge, and SOC as new columns to the existing dataframe 'df'
df['charge'] = [pyo.value(model.charge[t]) for t in model.t]
df['discharge'] = [pyo.value(model.discharge[t]) for t in model.t]
df['soc_end_of_hour'] = [pyo.value(model.soc[t]) for t in model.t]


# Print the total curtailment
print('Total Curtailment: ', round(sum(df['Energy Balance [MWh]'])/(10**6)*(-1),1),'TWh')

# Display or save the updated DataFrame
df.head(15)

# Visualization of results
final_cols = ['Demand [MWh]', 'Nuclear [MWh]', 'Gas [MWh]', 'Solar [MWh]', 'Wind [MWh]']
df.iloc[:1000, :][final_cols].plot(title='Energy Generation and Demand', figsize=(12, 6))
plt.ylabel('Energy Generation / Demand [MWh]')
plt.show()


### Financial calculations

# Total system cost:
    
# Get optimized values of decision variables from the model
Pnuc_val = pyo.value(model.Pnuc)
Ppgas_val = pyo.value(model.Ppgas)
wind_scale_val = pyo.value(model.wind_scale)
solar_scale_val = pyo.value(model.solar_scale)


CAPEX_nuc = Pnuc_val * 10000 * 10**3
OPEX_nuc = 8000 * 21.23

# Gas plant costs
CAPEX_gas = Ppgas_val * 588.6 * 10**3
OPEX_gas = sum(pyo.value(model.Pgas[t]) * 56.33 for t in model.t)

# Solar plant costs
CAPEX_solar = solar_scale_val * 659.7 * 10**3
OPEX_solar = 1000 * 30.55

# Wind plant costs
CAPEX_wind = wind_scale_val * 1373.4 * 10**3
OPEX_wind =  2000 * 50.47


total_cost_lifetime = ((CAPEX_nuc * (lifetime_nuclear / lifetime_analyzed) + OPEX_nuc * lifetime_analyzed) +
            (CAPEX_gas * (lifetime_gas / lifetime_analyzed) + OPEX_gas * lifetime_analyzed) +
            (CAPEX_solar + OPEX_solar * lifetime_analyzed) +
            (CAPEX_wind + OPEX_wind * lifetime_analyzed))


print(round(total_cost_lifetime / (10**9),2),"Billion EUR total cost over lifetime")
total_cost_yearly = total_cost_lifetime / lifetime_analyzed
print(round(total_cost_lifetime / (10**9),2),"Billion EUR total cost per year")

# Cost per MW installed [EUR / MWh]
cost_per_mw_installed = total_cost_lifetime / (Pnuc_val + Ppgas_val + wind_scale_val + solar_scale_val)
print(round(cost_per_mw_installed / (10**6),2), "MEUR of Investment Cost per MW of installed capacity (all technologies together)")

total_opex_yearly = (OPEX_nuc + OPEX_gas + OPEX_solar + OPEX_wind)
print("Yearly OPEX: ",total_opex_yearly/(10**6), "Million EUR")

# LCOE
lcoe = total_cost_yearly / sum(pyo.value(model.demand[t]) for t in model.t)
print("LCOE: ", round(lcoe,2), 'EUR / MWh')



