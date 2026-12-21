-- App plumbing (not a worklist): the fixed "now" and window of the
-- simulated MAR (story 1.5). Pages pass these values into worklist queries
-- as :as_of and :window_hours.
SELECT as_of, window_hours
FROM simulation_setting;
