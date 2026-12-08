# data-centre-RL

Reproducing Zhan et al.'s 'DATA CENTER COOLING SYSTEM OPTIMIZATION USING OFFLINE REINFORCEMENT LEARNING'[1] method on two datasets and experimenting with parameters to test resilience.

---

## RL Method

(see [1] for paper)

**What is it?**

- Physics-informed offline deep RL, cooling control learned from a site's historical log with no simulator or live experiments. A plant model constrained by time-symmetry ensures reliable learning even with limited data

**Why this one?**

- Strongest field result among newer methods reviewed, 14-21% energy cooling savings over 2,000+ hours in a production data centre. Learning from historical records is also how real operators would implement a model.

**The gap...**

- This method has never been tested or reproduced on other datasets.

**How?**

- Building on the Time-Symmetry regularised offline RL (TSRL) open-source code [2] which Zhan et al.'s method was inspired by and built on, I will reimplement their plant model, critic loss, actor loss, reward form and hyperparameters as laid out in their paper.
- This will then be tested on two datasets, AlphaDataCenterCooling [3] which has a simulator and real action log, and CINECA M100 ExaData [4], added as a test of the model on historical data only with no simulator.

**Why these datasets and why do this experiment?**

- These datasets provide an opportunity to test out a promising method in datacentre cooling on data centres with different layouts, cooling set-ups, and data collection methodologies. I will explore how well the method carries over with minimal modification, and potentially how easy it is to adapt the method to new cases.

---

## Dataset 1 - AlphaDataCenterCooling

(see [3])

**What is it?**

- A real data-centre chiller plant's log from March 2022 to 2023 at 5 minute time intervals, includes all 100 operator control actions and comes with a modelica simulator of the plant.

**Why this one?**

- Only public data-centre dataset with both real operator actions to learn from and a simulator to test the learned controller.

**What will it test?**

- Tests the method on a chiller plant (as opposed to room air-cooling in the original paper) against the operator's own actions
- Data can be split to test performance on each season and performance with different data resolutions.

---

## Dataset 2 - CINECA M100 Exadata

(see [4])

**What is it?**

- Monitoring data from the Marconi100 supercomputer's data centre in Bologna. Useful data logged between April 2021 to September 2022.
- Three parts: AC unit data with fan speed, free-cooling valve, compressor use and setpoints per unit, a liquid-cooling loop with temperature setpoint and pump and valve commands, metered power for AC, liquid cooling and chillers.

**Why this one?**

- Only other public data-centre dataset I could find with logged control actions
- The air-cooling side closely matches the set-up in Zhan et al: fan speed and valve control on air-cooling units, but also has a liquid-cooled component, allowing the transfer to hybrid setups to be tested without many confounding variables.

**What will it test?**

- Whether the method carries over to a different data centre with only historical data available and no simulator.

---

## References

[1] Zhan, X., Zhu, X., Cheng, P., Hu, X., He, Z., Geng, H., Leng, J., Zheng, H., Liu, C., Hong, T., Liang, Y., Liu, Y., & Zhao, F. (2025). Data center cooling system optimization using offline reinforcement learning. *International Conference on Learning Representations (ICLR 2025)*. https://doi.org/10.48550/arXiv.2501.15085

[2] Cheng, P., Zhan, X., Wu, Z., Zhang, W., Song, S., Wang, H., Lin, Y., & Jiang, L. (2023). Look beneath the surface: Exploiting fundamental symmetry for sample-efficient offline RL. *Advances in Neural Information Processing Systems 36 (NeurIPS 2023)*. https://doi.org/10.48550/arXiv.2306.04220. Code: https://github.com/pcheng2/TSRL

[3] Wu, S., Zheng, W., Wang, Z., Chen, G., Yang, P., Yue, S., Li, D., & Wu, Y. (2025). AlphaDataCenterCooling: A virtual testbed for evaluating operational strategies in data center cooling plants. *Applied Energy, 380*, 125100. https://doi.org/10.1016/j.apenergy.2024.125100. Code and data: https://github.com/wfzheng/AlphaDataCenterCooling

[4] Borghesi, A., Di Santi, C., Molan, M., Seyedkazemi Ardebili, M., Mauri, A., Guarrasi, M., Galetti, D., Cestari, M., Barchi, F., Benini, L., Beneventi, F., & Bartolini, A. (2023). M100 ExaData: A data collection campaign on the CINECA's Marconi100 Tier-0 supercomputer. *Scientific Data, 10*, 288. https://doi.org/10.1038/s41597-023-02174-3. Data: Zenodo, https://doi.org/10.5281/zenodo.7588815 to https://doi.org/10.5281/zenodo.7590583 (CC BY 4.0)

---

## REPO GUIDE

- **DATA** - readme with an overview of the exact variables measured in the sets, some graphs visualising the data
- **EXTERNAL** - unchanged third-party code (TSRL)
- **SOURCE** - the code used to adapt the datasets, create the plant model, run the actor-critic model, and evaluate results
- **SCRIPTS** - entry points that call the files in SOURCE and download datasets
- **RESULTS** - results of tests and writeup
