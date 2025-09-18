// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

// Performance Bond Status Constants
const PerformanceBondStatus = {
    PERFORMANCE_BOND_INITIATED: "Performance Bond Initiated",
    PERFORMANCE_BOND_SUBMITTED: "Performance Bond Submitted",
    REQUESTED_SECURITY_BOND_RETURN: "Requested Security Bond Return",
    SECURITY_BOND_RETURNED: "Security Bond Returned",
    REQUESTED_PERFORMANCE_BOND_RETURN: "Requested Performance Bond Return",
    PERFORMANCE_BOND_RETURNED: "Performance Bond Returned",
    CONVERTED_TO_PERFORMANCE: "Converted to Performance"
};

// Status indicator mappings
const STATUS_INDICATORS = {
    [PerformanceBondStatus.PERFORMANCE_BOND_INITIATED]: {
        label: __("Performance Bond Initiated"),
        color: "blue",
        filter: "status,=,Performance Bond Initiated"
    },
    [PerformanceBondStatus.PERFORMANCE_BOND_SUBMITTED]: {
        label: __("Performance Bond Submitted"),
        color: "green",
        filter: "status,=,Performance Bond Submitted"
    },
    [PerformanceBondStatus.REQUESTED_SECURITY_BOND_RETURN]: {
        label: __("Requested Security Bond Return"),
        color: "yellow",
        filter: "status,=,Requested Security Bond Return"
    },
    [PerformanceBondStatus.SECURITY_BOND_RETURNED]: {
        label: __("Security Bond Returned"),
        color: "green",
        filter: "status,=,Security Bond Returned"
    },
    [PerformanceBondStatus.REQUESTED_PERFORMANCE_BOND_RETURN]: {
        label: __("Requested Performance Bond Return"),
        color: "green",
        filter: "status,=,Requested Performance Bond Return"
    },
    [PerformanceBondStatus.PERFORMANCE_BOND_RETURNED]: {
        label: __("Performance Bond Returned"),
        color: "purple",
        filter: "status,=,Performance Bond Returned"
    },
    [PerformanceBondStatus.CONVERTED_TO_PERFORMANCE]: {
        label: __("Converted to Performance"),
        color: "orange",
        filter: "status,=,Converted to Performance"
    }
};

frappe.listview_settings['Performance Bond'] = {
    get_indicator: function(doc) {
        // Draft status
        if (doc.docstatus === 0) {
            return [__("Draft"), "grey", "docstatus,=,0"];
        }
        
        // Submitted status
        if (doc.docstatus === 1) {
            const indicator = STATUS_INDICATORS[doc.status];
            if (indicator) {
                return [indicator.label, indicator.color, indicator.filter];
            }
        }
        
        // Fallback for unknown status
        return [__("Unknown"), "grey"];
    }
};
